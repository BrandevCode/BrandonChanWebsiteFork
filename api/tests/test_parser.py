import pytest

from app.notion.parser import clean_slug, normalize_title, youtube_id


@pytest.mark.parametrize("title,slug", [
    # Every case below is a real post whose URL is in today's sitemap.
    ("I Made my First Solo-Developed Video Game", "i-made-my-first-solo-developed-video-game"),
    ("SFU SIAT Program - First Year Projects ", "sfu-siat-program--first-year-projects"),
    ("Stop searching for your passion.. Just Start! ", "stop-searching-for-your-passion-just-start"),
    ("What’s Point of Exercise?", "whats-point-of-exercise"),
    ("What’s the Point of Note-Taking?", "whats-the-point-of-note-taking"),
    ("Newbie learns Unity - Tank Unity Multiplayer", "newbie-learns-unity--tank-unity-multiplayer"),
    ("10 Personal Finance Lessons", "10-personal-finance-lessons"),
    ("What it’s like to Work as a Programmer", "what-its-like-to-work-as-a-programmer"),
    ("Hey, It’s Brandon", "hey-its-brandon"),
])
def test_normalize_title_matches_current_urls(title, slug):
    assert normalize_title(title) == slug


def test_clean_slug():
    assert clean_slug(" /My-Post/ ") == "my-post"
    assert clean_slug("bad slug!") is None
    assert clean_slug("") is None


@pytest.mark.parametrize("url,vid", [
    ("https://www.youtube.com/watch?v=941JfJo0rbg", "941JfJo0rbg"),
    ("https://www.youtube.com/watch?v=19JoyvnGHD0&list=PLx", "19JoyvnGHD0"),
    ("https://youtu.be/rzBVTPaUUDg", "rzBVTPaUUDg"),
    ("https://www.youtube.com/shorts/62m6Cx3G8QE", "62m6Cx3G8QE"),
    ("https://vimeo.com/123", None),
])
def test_youtube_id(url, vid):
    assert youtube_id(url) == vid
