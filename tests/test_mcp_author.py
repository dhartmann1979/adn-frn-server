"""✍️ 2.49: full author access over MCP – pictures with free size and position, galleries, topic image, delete, rights."""
import pytest

from frnadn import htmlsafe, mcp
from tests.test_mcp import H, PNG, client, make, rpc, tool  # noqa: F401  (fixture)


@pytest.fixture
def full(client):
    client.post("/api/admin/mcp/settings", json={"enabled": True}, headers=H)
    tok, item = make(client, scopes=list(mcp.FULL_SCOPES))
    return client, tok, item


def body_of(c, nid):
    return c.A.ctx.db.q("SELECT body FROM news WHERE id = ?", (nid,))[0]["body"]


def test_pictures_free_size_position_gallery_and_placeholders(full):
    c, tok, _ = full
    g = tool(c, tok, "gallery_upload", {"data": PNG, "name": "Shack"})["structuredContent"]["id"]
    r = tool(c, tok, "news_create_draft", {
        "title": "Kreativ", "body": "Einstieg\n\n[[bild:2]]\n\nText neben dem Bild\n\n[[bild:3]]\n\nSchluss",
        "images": [{"gallery_id": g, "position": "wide", "look": ["shadow"], "caption": "Über die volle Breite"},
                   {"gallery_id": g, "position": "left", "size": "s", "gap": 20, "look": ["round", "frame"]},
                   {"gallery": [{"gallery_id": g, "caption": "Vorher"}, {"data": PNG, "caption": "Nachher"}, {"gallery_id": g}],
                    "columns": 3, "caption": "Drei Ansichten", "position": "right", "width": 55}]})
    assert not r.get("isError"), r
    b = body_of(c, r["structuredContent"]["id"])
    # picture 1 (no placeholder) on top, as a frame with caption over the full width
    assert b.index('<figure class="n8-fig n8-shadow" data-wrap="wide"') < b.index("Einstieg")
    assert "<figcaption>Über die volle Breite</figcaption>" in b and "width: 100%" in b
    # picture 2 exactly at its placeholder, small on the left with text around it
    assert b.index('data-wrap="left"') < b.index("Text neben dem Bild") and "float: left; width: 30%; margin: 4px 20px 20px 0" in b
    assert 'class="n8-round n8-frame"' in b
    # picture 3 is a gallery of three, floating right at 55 %
    assert '<div class="n8-gallery n3" data-wrap="right" data-gap="16" style="float: right; width: 55%' in b
    assert b.count('<figure class="n8-fig">') == 3 and '<small class="n8-gcap">Drei Ansichten</small>' in b
    assert "[[bild:" not in b
    # a placeholder without picture is refused
    bad = tool(c, tok, "news_create_draft", {"title": "x", "body": "[[bild:4]]", "images": [{"gallery_id": g}]})
    assert bad["isError"] and "bild:4" in bad["content"][0]["text"]
    bad = tool(c, tok, "news_create_draft", {"title": "x", "body": "y", "images": [{"gallery": [{"gallery_id": g}]}]})
    assert bad["isError"]


def test_htmlsafe_keeps_the_layouts_and_drops_the_rest():
    h = ('<figure class="n8-fig n8-shadow evil" data-wrap="right" data-gap="16" style="float: right; width: 40%; position: fixed">'
         '<img src="/api/portal/media/3" onerror="x()"><figcaption>Hi</figcaption></figure>'
         '<div class="n8-gallery n3" data-wrap="wide" data-gap="99x"><img src="https://evil.example/x.png"><img src="/api/portal/media/4"></div>')
    out = htmlsafe.clean(h, lambda s: s.startswith("/api/portal/media/"))
    assert 'class="n8-fig n8-shadow"' in out and 'data-wrap="right"' in out and "float: right; width: 40%" in out
    assert "position" not in out and "onerror" not in out and "evil" not in out
    assert '<div class="n8-gallery n3" data-wrap="wide">' in out and "media/4" in out


def test_topic_image_layout_and_remove(full):
    c, tok, _ = full
    r = tool(c, tok, "news_create_draft", {"title": "Titelbild", "body": "x", "topic_image": PNG, "topic_image_layout": "right",
                                           "topic_image_size": "l", "topic_image_focus": "top", "topic_image_alt": "Antenne"})["structuredContent"]
    d = tool(c, tok, "news_get", {"id": r["id"]})["structuredContent"]
    assert d["topic_image"] == {**d["topic_image"], "present": True, "layout": "right", "size": "l", "focus": "top", "alt": "Antenne"}
    tool(c, tok, "news_update", {"id": r["id"], "topic_image_remove": True})
    d = tool(c, tok, "news_get", {"id": r["id"]})["structuredContent"]
    assert d["topic_image"]["present"] is False and d["topic_image"]["layout"] == "right"
    assert tool(c, tok, "news_update", {"id": r["id"], "topic_image": "data:image/png;base64,AAAA"})["isError"]


def test_list_filters_delete_and_rights(full):
    c, tok, _ = full
    a = tool(c, tok, "news_create_draft", {"title": "Entwurf A", "body": "x", "category": "event"})["structuredContent"]["id"]
    b = tool(c, tok, "news_create_draft", {"title": "Live B", "body": "y"})["structuredContent"]["id"]
    tool(c, tok, "news_publish", {"id": b, "published": True})
    ids = lambda **k: [x["id"] for x in tool(c, tok, "news_list", k)["structuredContent"]["items"]]
    assert ids(status="draft") == [a] and ids(status="published") == [b] and ids(category="event") == [a]
    # delete needs news.delete, published ones also news.publish
    tok2, _ = make(c, scopes=["news.read", "news.write", "news.delete"])
    assert tool(c, tok2, "news_delete", {"id": b})["isError"]
    assert tool(c, tok2, "news_delete", {"id": a})["structuredContent"]["deleted"]
    tok3, _ = make(c)
    assert "news_delete" not in [t["name"] for t in rpc(c, tok3, "tools/list").json()["result"]["tools"]]
    assert tool(c, tok, "news_delete", {"id": b})["structuredContent"]["deleted"]
    assert tool(c, tok, "news_get", {"id": b})["isError"]
    assert any(x["action"] == "mcp_news_deleted" for x in c.get("/api/admin/mcp").json()["log"])


def test_gallery_rename_and_delete_but_not_while_shown(full):
    c, tok, _ = full
    g = tool(c, tok, "gallery_upload", {"data": PNG, "name": "Alt"})["structuredContent"]["id"]
    assert tool(c, tok, "gallery_update", {"id": g, "name": "Neu", "kind": "icon"})["structuredContent"]["name"] == "Neu"
    n = tool(c, tok, "news_create_draft", {"title": "Mit Bild", "body": "x", "images": [{"gallery_id": g, "position": "right"}]})["structuredContent"]["id"]
    tool(c, tok, "news_publish", {"id": n, "published": True})
    r = tool(c, tok, "gallery_delete", {"id": g})
    assert r["isError"] and f"#{n}" in r["content"][0]["text"]
    tool(c, tok, "news_publish", {"id": n, "published": False})
    assert tool(c, tok, "gallery_delete", {"id": g})["structuredContent"]["result"] == "deleted"


def test_change_rights_of_a_connection_at_once(full):
    c, tok, _ = full
    t2, item = make(c)
    names = lambda: {t["name"] for t in rpc(c, t2, "tools/list").json()["result"]["tools"]}
    assert "news_delete" not in names()
    r = c.post(f"/api/admin/mcp/tokens/{item['id']}/scopes", json={"full": True}, headers=H).json()
    assert set(r["item"]["scopes"]) == set(mcp.FULL_SCOPES) and {"news_delete", "news_publish"} <= names()
    assert c.post(f"/api/admin/mcp/tokens/{item['id']}/scopes", json={"scopes": ["nix"]}, headers=H).status_code == 400
    c.post(f"/api/admin/mcp/tokens/{item['id']}/scopes", json={"scopes": ["news.read"]}, headers=H)
    assert names() == {"authoring_guide", "news_list", "news_get"}
    assert any(x["action"] == "mcp_token_scopes" for x in c.get("/api/admin/mcp").json()["log"])


def test_guide_and_creative_release(full):
    c, tok, _ = full
    gd = tool(c, tok, "authoring_guide", {})["structuredContent"]
    assert "wide" in gd["pictures"]["positions"] and gd["recipes"] and "kreativ" in gd["creative_rule"]
    init = rpc(c, tok, "initialize", {"protocolVersion": "2025-06-18"}).json()["result"]
    assert "CREATIVELY" in init["instructions"]
    # release without layout: picture 1 floats right of the highlights, the others become a gallery
    d = tool(c, tok, "release_announce", {"system": "portal", "version": "9.1.0", "highlights": ["A", "B"], "changelog": "### Neu\n- x",
                                          "images": [{"data": PNG, "caption": "Eins"}, {"data": PNG}, {"data": PNG}]})["structuredContent"]
    b = body_of(c, d["id"])
    assert b.index('data-wrap="right"') < b.index("✨ Das Wichtigste") < b.index("n8-gallery n2") < b.index("📋 Alle Änderungen")
    # with placeholders and own layouts everything is free; own topic image → wide on top
    d = tool(c, tok, "release_announce", {"system": "portal", "version": "9.2.0", "changelog": "### Neu\n\n[[bild:1]]\n\n- x",
                                          "topic_image": PNG, "images": [{"data": PNG, "position": "left", "size": "xs"}]})["structuredContent"]
    b = body_of(c, d["id"])
    assert b.index("<h4>Neu</h4>") < b.index("float: left; width: 20%") < b.index("<li>x")
    assert c.A.ctx.db.q("SELECT image_layout FROM news WHERE id = ?", (d["id"],))[0]["image_layout"] == "wide"


def test_release_link_not_nested(full):
    c, tok, _ = full
    d = tool(c, tok, "release_announce", {"system": "portal", "version": "9.3.0", "changelog": "- x",
                                          "link": "https://github.com/dhartmann1979/adn-frn-server/releases",
                                          "auto_downloads": False})["structuredContent"]
    b = body_of(c, d["id"])
    assert b.count("<a ") == 1 and '>https://github.com/dhartmann1979/adn-frn-server/releases</a>' in b
