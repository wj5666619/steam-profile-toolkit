"""Offline browser checks. All HTTP requests are intercepted, including POST."""
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright, expect

script = Path(__file__).parents[1] / "data/resource/extension/wj5666619-manager/manager.js"
owner = "76561198000000000"
endpoint = "https://steamcommunity.com/profiles/" + owner + "/"


def scenario(browser, mode):
    ids = list(range(100, 123))
    posts = []
    page = browser.new_page()
    page.set_default_timeout(6500)

    def fake(route):
        req = route.request
        url = urlsplit(req.url)
        if req.resource_type == "image":
            return route.fulfill(content_type="image/svg+xml", body='<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"/>')
        if req.url == endpoint:
            account = "0" if mode == "account" and req.resource_type == "fetch" else owner
            body = f"""<script>g_steamID = "{account}";g_sessionID="mock";
                g_rgProfileData = {{"steamid":"{owner}"}};</script>
                <div class="myworkshop_showcase"><a data-publishedfileid="100"></a></div>"""
        elif "myworkshopitemsforshowcase" in url.path:
            p = int(parse_qs(url.query)["p"][0])
            start = 9*(p-1)
            chunk = ids[start:start+9]
            body = f'<div class="workshopBrowsePagingInfo">Showing {start+1}-{start+len(chunk)} of {len(ids)} entries</div>'
            body += "".join(f'<a class="ugc" data-appid="{481 if i==101 else 480}" data-publishedfileid="{i}"><img class="workshopItemPreviewImage" src="https://images.steamusercontent.com/ugc/{i}/ACDC/?w=1"></a>' for i in chunk)
        elif url.path == "/sharedfiles/delete" and req.method == "POST":
            fields = parse_qs(req.post_data)
            assert fields["sessionid"] == ["mock"]
            i = int(fields["id"][0])
            posts.append(i)
            if mode == "limit":
                return route.fulfill(status=429)
            if mode != "unknown":
                ids.remove(i)
            return route.fulfill(json={"success": 1})
        else:
            return route.abort()
        route.fulfill(content_type="text/html", body=body)

    page.route("**/*", fake)
    page.goto(endpoint)
    page.evaluate("() => { Array.from = list => [...list]; }")
    page.add_script_tag(content=script.read_text(encoding="utf-8"))
    if mode == "account":
        expect(page.locator("#status")).to_contain_text("无法确认")
        expect(page.locator("#remove")).to_be_disabled()
    else:
        boxes = page.locator("article input")
        expect(boxes).to_have_count(23)
        expect(boxes.nth(0)).to_be_disabled()
        expect(boxes.nth(1)).to_be_disabled()
        page.locator("#all").click()
        expect(page.locator("input:checked")).to_have_count(21)
        page.locator("#none").click()
        for i in [2, 22]:
            boxes.nth(i).check()
        page.once("dialog", lambda d: d.dismiss())
        page.locator("#remove").click()
        assert not posts
        page.once("dialog", lambda d: d.accept("删除 2"))
        page.locator("#remove").click()
        if mode == "stop":
            expect(page.locator("article b").nth(2)).to_have_text("提交中…")
            page.locator("#end").click()
        expect(page.locator("#end")).to_be_hidden(timeout=16000)
        expected = {"limit": "限流", "unknown":"待核对", "stop":"未执行 1", "ok":"已移除 2 件"}
        expect(page.locator("dialog")).to_contain_text(expected[mode])
        assert posts == ([102,122] if mode == "ok" else [102])
    print(mode, "OK", flush=True)
    page.close()


def category_checks(browser):
    page = browser.new_page()
    page.set_default_timeout(8000)
    current = {"images":[201,202,203], "guides":[301,302,303]}
    posts = []
    favorites = False

    def fake(route):
        req = route.request
        url = urlsplit(req.url)
        if req.resource_type == 'image':
            return route.fulfill(content_type="image/svg+xml", body='<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"/>')
        if req.method == 'POST':
            fields = parse_qs(req.post_data)
            assert fields['sessionid'] == ['mock']
            if url.path.endswith('/imagesaction'):
                assert fields == {'sessionid':['mock'], 'action':['delete'], 'screenshots[203]':['on']}
                current['images'].remove(203)
                posts.append(203)
            else:
                assert url.path == '/sharedfiles/delete' and fields['appid'] == ['760']
                idx = int(fields['id'][0])
                current['guides'].remove(idx)
                posts.append(idx)
            return route.fulfill(json={'success':1})
        if req.url == endpoint:
            body = f"""<script>g_steamID="{owner}";g_sessionID="mock";g_rgProfileData={{"steamid":"{owner}"}};</script>
                <a data-publishedfileid="201"></a><a href="/sharedfiles/filedetails/?id=301"></a>"""
        elif "myworkshopitemsforshowcase" in url.path:
            body = '<div class="workshopBrowseNoItems"></div>'
        else:
            art = url.path.endswith('/images/')
            kind = 'images' if art else 'guides'
            query = parse_qs(url.query)
            assert query['browsefilter'] == ['myfiles']
            assert art or query['section'] == ['guides']
            first = (int(query['p'][0]) - 1) * 2
            ids = current[kind][first:first+2]
            radio = 'favoritedbyuser' if favorites else 'byuser'
            body = f'<a class="sectionTab active {kind}"></a><input id="{radio}" checked>'
            info = f'Showing {first+1} - {first+len(ids)} of {len(current[kind])}'
            if art:
                body += f'<div>{info}<div class="pagingPageLinks"></div></div><form id="BatchScreenshotManagement"><input id="BatchScreenshotManagementAction" name="action">'
            else:
                body += f'<div class="workshopBrowsePagingInfo">{info} entries</div>'
            for i in ids:
                src = f'https://images.steamusercontent.com/ugc/{i}/ABCD/?w=100'
                if art:
                    body += f"""<a class="profile_media_item" data-publishedfileid="{i}" data-appid="767">
                        <div class="imgWallItem" style="background-image:url('{src}')"><input type="checkbox" name="screenshots[{i}]"></div></a>"""
                else:
                    body += f"""<div class="workshopItemCollectionContainer"><a class="workshopItemCollection" data-publishedfileid="{i}" data-appid="760">
                        <img class="workshopItemPreviewImage" src="{src}"></a><div class="workshopItemTitle">Guide {i}</div></div>"""
        route.fulfill(content_type="text/html", body=body)

    page.route("**/*", fake)
    page.goto(endpoint)
    page.add_script_tag(content=script.read_text(encoding="utf-8"))
    for kind in ['art','guide','art']:
        page.locator('[data-type='+kind+']').click()
        boxes = page.locator("article input")
        expect(boxes).to_have_count(3)
        expect(boxes.first).to_be_disabled()
        expect(page.locator("input:checked")).to_have_count(0)
        boxes.last.check()
        if kind == 'art' and not posts:
            continue
        if kind == 'guide':
            expect(page.locator('article h3').last).to_have_text('Guide 303')
            boxes.nth(1).check()
        count = 2 if kind == 'guide' else 1
        page.once('dialog', lambda d: d.accept(f'删除 {count}'))
        page.locator('#remove').click()
        expect(page.locator('[data-type=workshop]')).to_be_disabled()
        expect(page.locator('#status')).to_contain_text(f'已移除 {count} 件', timeout=16000)
    assert posts == [302,303,203]
    favorites = True
    page.locator('[data-type=guide]').click()
    expect(page.locator('#status')).to_contain_text('无法确认')
    expect(page.locator('#remove')).to_be_disabled()
    page.close()
    print('category isolation, pagination, locks, favorites, artwork and guide deletion OK', flush=True)


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        category_checks(browser)
        for name in ["account", "limit", "unknown", "stop", "ok"]:
            scenario(browser, name)
        browser.close()
