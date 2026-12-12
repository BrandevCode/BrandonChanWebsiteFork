from tests.conftest import DIET, GAME, SFU
from tests.fake_notion import ROOT


def test_health(client):
    assert client.get("/api/v1/health").json() == {"status": "ok", "notion_configured": True, "detail": None}


def test_list_only_published(client):
    r = client.get("/api/v1/articles")
    assert r.status_code == 200
    assert "s-maxage=60" in r.headers["cache-control"]
    slugs = [a["slug"] for a in r.json()["articles"]]
    # Newest first; unchecked Public (diet post) and posts without a date are left out.
    assert slugs == ["i-made-my-first-solo-developed-video-game", "sfu-siat-program--first-year-projects"]


def test_list_filter_by_tag(client):
    r = client.get("/api/v1/articles", params={"tag": "code"})
    assert [a["slug"] for a in r.json()["articles"]] == ["sfu-siat-program--first-year-projects"]
    r = client.get("/api/v1/articles", params={"tag": "game-dev"})
    assert [a["slug"] for a in r.json()["articles"]] == ["i-made-my-first-solo-developed-video-game"]


def test_slug_property_wins(fake, client):
    fake.pages[SFU]["properties"]["Slug"]["rich_text"] = [{"plain_text": "sfu-projects", "type": "text",
                                                           "text": {"content": "sfu-projects"}, "annotations": {}}]
    assert client.get("/api/v1/articles/sfu-projects").status_code == 200
    assert client.get("/api/v1/articles/sfu-siat-program--first-year-projects").status_code == 404


def test_article(client):
    r = client.get("/api/v1/articles/i-made-my-first-solo-developed-video-game")
    assert r.status_code == 200
    a = r.json()
    assert a["cover"] == f"/api/v1/media/cover/{GAME}"
    assert a["previous"] == {"slug": "sfu-siat-program--first-year-projects",
                             "title": "SFU SIAT Program - First Year Projects"}
    assert a["next"] is None
    types = [b["type"] for b in a["blocks"]]
    assert types == ["heading_1", "paragraph", "numbered_list_item", "image", "column_list",
                     "callout", "heading_1", "video", "unsupported"]
    # Duplicate headings get unique anchors for the table of contents.
    assert [t["id"] for t in a["toc"]] == ["1-keep-it-simple", "1-keep-it-simple-2"]
    para = a["blocks"][1]["rich_text"]
    assert para[0]["bold"] and para[1]["href"] == "https://example.com"
    assert a["blocks"][3]["url"] == "/api/v1/media/block/g4"
    assert a["blocks"][3]["caption"][0]["text"] == "Oh no!"
    cols = a["blocks"][4]["columns"]
    assert [c["ratio"] for c in cols] == [0.3125, 0.6875]
    assert cols[0]["children"][0]["url"] == "/api/v1/media/block/ccccccc1-0000-4000-8000-000000000003"
    assert a["blocks"][5]["icon"] == "💡"
    assert a["blocks"][5]["children"][0]["url"] == "https://brandev.itch.io/plants-vs-bubbles"
    assert a["blocks"][7]["youtube_id"] == "62m6Cx3G8QE"
    assert a["reading_minutes"] == 1


def test_unpublished_article_404(client):
    assert client.get("/api/v1/articles/thoughts-on-my-diet").status_code == 404


def test_bad_slug_rejected(client):
    assert client.get("/api/v1/articles/..%2Fsecret").status_code in (404, 422)


def test_tags(client):
    assert client.get("/api/v1/tags").json() == [{"name": "Code", "count": 1}, {"name": "Game Dev", "count": 1}]


def test_site_intro_stops_at_database(client):
    s = client.get("/api/v1/site").json()
    assert s["title"] == "Hey, It's Brandon"
    assert s["avatar"] == f"/api/v1/media/icon/{ROOT}"
    assert [b["rich_text"][0]["text"] for b in s["intro"]] == ["Welcome to my blog."]


def test_about(client):
    p = client.get("/api/v1/pages/about").json()
    assert p["title"] == "About"
    assert [b["type"] for b in p["blocks"]] == ["paragraph", "bookmark"]


def test_media_redirects_for_public_content(client):
    r = client.get(f"/api/v1/media/cover/{GAME}")
    assert r.status_code == 302 and r.headers["location"] == "https://files.notion.test/cover.png"
    assert "s-maxage=1800" in r.headers["cache-control"]
    assert client.get("/api/v1/media/block/ccccccc1-0000-4000-8000-000000000003").headers["location"] == "https://files.notion.test/c.gif"
    assert client.get(f"/api/v1/media/icon/{ROOT}").headers["location"] == "https://files.notion.test/me.gif"


def test_media_hidden_for_unpublished(client):
    assert client.get("/api/v1/media/block/dddddddd-0000-4000-8000-000000000004").status_code == 404
    assert client.get(f"/api/v1/media/cover/{DIET}").status_code == 404


def test_retries_rate_limit(fake, client):
    fake.fail_next = [429, 503]
    assert client.get("/api/v1/articles").status_code == 200


def test_gives_up_cleanly(fake, client):
    fake.fail_next = [503, 503, 503, 503]
    r = client.get("/api/v1/articles")
    assert r.status_code == 502 and r.json() == {"detail": "Content source unavailable"}
    assert r.headers["cache-control"] == "no-store"


def test_serves_last_good_copy_when_notion_fails(fake, service, client):
    assert client.get("/api/v1/articles").status_code == 200
    service.cache._data["articles"] = (0, service.cache._data["articles"][1])  # expire it
    fake.fail_next = [503, 503, 503, 503]
    assert client.get("/api/v1/articles").status_code == 200


def test_not_configured(settings, fake):
    import httpx
    from fastapi.testclient import TestClient

    from app import main
    from app.config import Settings
    from app.content import ContentService
    from app.notion.client import NotionClient

    s = Settings(notion_token="")
    svc = ContentService(s, NotionClient(s, transport=httpx.MockTransport(fake.handler)))
    main.app.dependency_overrides[main.get_service] = lambda: svc
    main.app.dependency_overrides[main.get_settings] = lambda: s
    with TestClient(main.app) as c:
        assert c.get("/api/v1/articles").status_code == 503
        assert c.get("/api/v1/health").json()["status"] == "degraded"
    main.app.dependency_overrides.clear()
