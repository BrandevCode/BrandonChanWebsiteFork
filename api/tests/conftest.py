import httpx
import pytest
from fastapi.testclient import TestClient

from app import main
from app.config import Settings
from app.content import ContentService
from app.notion.client import NotionClient
from tests.fake_notion import ABOUT, ROOT, FakeNotion, block, post, rt

GAME = "2a665dcc-0429-804d-92d3-e993f3174fa5"
SFU = "2a565dcc-0429-80fb-bf2a-c1f649ef815b"
DIET = "2a565dcc-0429-8001-9e7c-f6bd6c94c145"
DRAFT = "11111111-1111-1111-1111-111111111111"


def build_fake() -> FakeNotion:
    fake = FakeNotion()
    fake.add_page(post(GAME, "I Made my First Solo-Developed Video Game", "2025-11-09", tags=("Game Dev",),
                       cover={"type": "file", "file": {"url": "https://files.notion.test/cover.png"}}))
    fake.add_page(post(SFU, "SFU SIAT Program - First Year Projects ", "2020-08-09", tags=("Code",),
                       cover={"type": "external", "external": {"url": "https://images.unsplash.com/x.jpg"}}))
    fake.add_page(post(DIET, "Thoughts on My Diet", "2021-12-05", public=False))
    fake.add_page(post(DRAFT, "No date yet", None))
    fake.add_page({"object": "page", "id": ROOT, "last_edited_time": "2026-01-01T00:00:00.000Z",
                   "parent": {"type": "workspace"}, "cover": None,
                   "icon": {"type": "file", "file": {"url": "https://files.notion.test/me.gif"}},
                   "properties": {"title": {"type": "title", "title": [rt("Hey, It's Brandon")]}}})
    fake.add_page({"object": "page", "id": ABOUT, "last_edited_time": "2026-01-01T00:00:00.000Z",
                   "parent": {"type": "page_id", "page_id": ROOT}, "cover": None, "icon": None,
                   "properties": {"title": {"type": "title", "title": [rt("About")]}}})

    fake.add_children(ROOT, [
        block("r1", "paragraph", ROOT, {"rich_text": [rt("Welcome to my blog.")]}),
        block("r2", "paragraph", ROOT, {"rich_text": []}),
        block("r3", "child_database", ROOT, {"title": "Posts"}),
        block("r4", "paragraph", ROOT, {"rich_text": [rt("after db")]}),
    ])
    fake.add_children(ABOUT, [block("a1", "paragraph", ABOUT, {"rich_text": [rt("Hey there!")]}),
                              block("a2", "bookmark", ABOUT, {"url": "https://brandev.itch.io/", "caption": []})])

    fake.add_children(GAME, [
        block("g1", "heading_1", GAME, {"rich_text": [rt("1. Keep it Simple 🙂")]}),
        block("g2", "paragraph", GAME, {"rich_text": [rt("Bold ", bold=True), rt("link", link="https://example.com")]}),
        block("g3", "numbered_list_item", GAME, {"rich_text": [rt("one two three")]}),
        block("g4", "image", GAME, {"type": "file", "file": {"url": "https://files.notion.test/a.png"},
                                    "caption": [rt("Oh no!")]}),
        block("g5", "column_list", GAME, {}, has_children=True),
        block("g6", "callout", GAME, {"rich_text": [rt("Play it")], "icon": {"type": "emoji", "emoji": "💡"},
                                      "color": "gray_background"}, has_children=True),
        block("g7", "heading_1", GAME, {"rich_text": [rt("1. Keep it Simple 🙂")]}),
        block("g8", "video", GAME, {"type": "external", "external": {"url": "https://www.youtube.com/shorts/62m6Cx3G8QE"}}),
        block("g9", "ai_block", GAME, {}),
    ])
    fake.add_children("g5", [block("c1c1c1c1-0000-4000-8000-000000000001", "column", "g5", {"width_ratio": 0.3125}, True, "block_id"),
                             block("c2c2c2c2-0000-4000-8000-000000000002", "column", "g5", {"width_ratio": 0.6875}, True, "block_id")])
    fake.add_children("c1c1c1c1-0000-4000-8000-000000000001", [block("ccccccc1-0000-4000-8000-000000000003", "image", "c1c1c1c1-0000-4000-8000-000000000001", {"type": "file", "file": {"url": "https://files.notion.test/c.gif"}},
                                   parent_type="block_id")])
    fake.add_children("c2c2c2c2-0000-4000-8000-000000000002", [block("ci2", "paragraph", "c2c2c2c2-0000-4000-8000-000000000002", {"rich_text": [rt("beside")]}, parent_type="block_id")])
    fake.add_children("g6", [block("cb1", "bookmark", "g6", {"url": "https://brandev.itch.io/plants-vs-bubbles"},
                                   parent_type="block_id")])
    fake.add_children(DIET, [block("dddddddd-0000-4000-8000-000000000004", "image", DIET, {"type": "file", "file": {"url": "https://files.notion.test/d.png"}})])
    return fake


@pytest.fixture
def fake() -> FakeNotion:
    return build_fake()


@pytest.fixture
def settings() -> Settings:
    return Settings(notion_token="test-token", max_retries=2)


@pytest.fixture
def service(fake, settings) -> ContentService:
    return ContentService(settings, NotionClient(settings, transport=httpx.MockTransport(fake.handler)))


@pytest.fixture
def client(service, settings):
    main.app.dependency_overrides[main.get_service] = lambda: service
    main.app.dependency_overrides[main.get_settings] = lambda: settings
    with TestClient(main.app, follow_redirects=False) as c:
        yield c
    main.app.dependency_overrides.clear()
