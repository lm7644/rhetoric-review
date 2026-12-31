"""离线浏览器回归：需 Playwright 和 Chromium。仅在隔离的浏览器实例中写入练习记录。"""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()


def check_exam(page):
    page.locator("a.examHome").click()
    page.locator(".quickTopics a", has_text="选择题").click()
    options = page.locator(".examChoices button")
    options.filter(has_text="风筝").click()
    page.goto(URL + "#/review")
    page.reload()
    page.locator(".studyPlan button", has_text="题型练习").click()
    options.filter(has_text="门外好像").click()
    assert page.evaluate("examAgain.size === 0")

    page.fill("#q", "诗歌赏析")
    page.keyboard.press("Enter")
    draft = page.locator(".examLab textarea")
    draft.fill("‘知’把春雨当作人来写。")
    page.reload()
    assert "春雨" in draft.input_value() and not page.locator(".modelAnswer").count()
    page.locator(".examAttempt button").click()
    done = page.locator(".examResult button.primary")
    assert done.is_disabled()
    for check in page.locator(".examChecks input").all():
        check.check()
    done.click()
    page.locator(".examNav a", has_text="总览").click()
    assert "已掌握 1 / 5" in page.locator(".examGroup", has_text="诗词鉴赏").inner_text()
    page.locator(".quickTopics a", has_text="诗词鉴赏").click()
    page.locator(".examNumbers a").nth(4).click()
    page.locator(".examLab", has_text="虞美人").wait_for()
    assert "虞美人" in page.locator(".examLab").inner_text()
    page.locator(".examAttempt button").click()
    page.locator(".modelAnswer").wait_for()
    assert "借景抒情" in page.locator(".modelAnswer").inner_text()


def check(page):
    page.set_default_timeout(5000)
    page.goto(URL)
    check_exam(page)
    page.goto(URL + "#/home")
    page.locator(".studyHero .primary").click()
    page.locator(".draft").fill("先试写，再核对")
    assert not page.locator(".studyAnswer .checkText").count()
    page.get_by_text("核对答案", exact=True).click()
    page.get_by_text("还需再练", exact=True).click()
    page.reload()
    page.locator(".studyActions button", has_text="还需再练").click()
    page.get_by_text("核对答案", exact=True).click()
    page.get_by_text("能独立做", exact=True).click()
    assert page.evaluate("drillNo.size === 0 && drillOK.size === 1")

    page.goto(URL + "#/guess")
    page.locator(".guesspg .solid").click()
    for _ in range(20):
        assert not page.locator(".guess-why").is_visible()
        options = page.locator(".gopt").all_text_contents()
        page.locator(".gopt").first.click()
        assert page.locator(".guess-why a").is_visible()
        assert page.evaluate("""() => {
          const item=GUESS[GG.order[GG.pos]];
          return $(".gopt.ok").textContent===item.a &&
            $(".guess-why").textContent.includes(item.why) &&
            $(".guess-why a").hash===kpRoute(item.ref);
        }""")
        assert options == page.locator(".gopt").all_text_contents()
        page.locator(".guesspg .solid").click()
    assert "5 / 20" in page.inner_text(".guesspg .big")
    page.reload()
    page.locator(".guesspg button", has_text="复练").click()
    assert page.evaluate("GG.order.length === 15")

    page.goto(URL + "#/cards")
    page.locator(".cardstats").wait_for()
    for width in [320, 390, 768, 1280]:
        page.set_viewport_size(dict(width=width, height=844))
        bad = page.evaluate("""() => {
          const ids = cardIds();
          openDeck(ids,"检查");
          return ids.filter((id, i) => {
            FC.pos=i; FC.flipped=true; renderCards();
            const d=document.querySelector(".fc-backdef");
            const easy=d.querySelector(".checkText");
            const defs=d.querySelectorAll(".sdef");
            const card=SLIM[id];
            return !d.clientHeight || d.scrollHeight>d.clientHeight+1 ||
              document.documentElement.scrollWidth>innerWidth ||
              easy?.innerText!==card.easy || defs.length!==card.d.length ||
              card.d.some((s,j)=>defs[j]?.innerText!==s);
          });
        }""")
        assert not bad, (width, bad)

    page.goto(URL + "#/outline")
    assert page.locator(".guideItem").count() == 46
    page.locator('[href="#/quiz/think"]').click()
    page.locator(".qz-card").wait_for()
    page.keyboard.press("Space")
    page.keyboard.press("2")
    page.goto(URL + "#/quiz/wrong")
    assert page.locator(".wrong-item").count() == 1
    page.locator(".quizpg .solid").click()
    page.keyboard.press("Space")
    page.keyboard.press("1")
    assert page.evaluate("wrong.size === 0")

    page.goto(URL + "#/chapters")
    assert page.locator(".guideItem").count() == 16
    page.goto(URL + "#/sprint")
    page.locator("select").select_option(label=f"全部 {page.evaluate('cardIds().length')} 条")
    assert page.locator(".sprint-item").count() == page.evaluate("cardIds().length")

    # Old offsets are from the original published page. Both concepts shared a star.
    page.evaluate("""() => {
      localStorage.setItem("hx_stars_v1", '["m5b-13"]');
      localStorage.removeItem("hx_split_stars_v1");
      localStorage.setItem("hx_hl_v1", '{"m5b-13":[[176,182]]}');
    }""")
    page.goto(URL + "#/marks")
    page.reload()
    assert page.evaluate("stars.has('m5b-13') && stars.has('m5b-20')")
    page.locator('.markLink[href$="m5b-20"]').click()
    assert "白发三千丈" in page.inner_text("mark.hl")
    page.locator("mark.hl").click()
    page.locator("article .star").click()
    page.reload()
    assert not page.locator("mark.hl").count()
    assert page.evaluate("stars.has('m5b-13') && !stars.has('m5b-20') && !!localStorage.getItem('hx_hl_v1')")

    page.goto(URL + "#/m8/s1/m8-02")
    page.locator("#slimbtn").click()
    page.locator(".recite-btn").click()
    page.locator(".slimcard .skey").click()
    page.locator(".slimcard .skey.revealed").wait_for()
    page.evaluate("""() => {
      localStorage.setItem("hx_wrong_v1", "{");
      localStorage.setItem("hx_hl_v2", '{"m8-02":[null]}');
      localStorage.setItem("hx_cards_ok_v1", "{}");
    }""")
    page.reload()
    page.locator("#studyNotice").wait_for()
    assert "负偏离" in page.inner_text(".slimcard")
    assert page.evaluate("drillOK.size === 1")
    page.goto((ROOT / "continuous.html").as_uri())
    page.locator('.hero a[href="#exam"]').click()
    page.locator(".quickTopics a", has_text="改写题").click()
    page.locator(".examAttempt button").click()
    assert "比喻、拟人" in page.locator(".modelAnswer").inner_text()
    page.locator(".hero .primary").click()
    assert not page.locator("#exam").is_visible()
    assert page.locator("#workbook .studyGroup").count() == 6
    page.fill("#q", "情境义")
    page.keyboard.press("Enter")
    page.wait_for_function("Math.abs(document.getElementById('m2-07').getBoundingClientRect().top)<180")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", help="可选 Chromium 可执行文件路径")
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.browser)
        tab = browser.new_page(viewport=dict(width=390, height=844), offline=True)
        errors = []
        tab.on("pageerror", lambda exc: errors.append(str(exc)))
        tab.on("request", lambda req: errors.append(req.url) if req.url.startswith("http") else None)
        check(tab)
        assert not errors, errors
        print(f"Chromium {browser.version}：题型指南、离线练习、错题、猜辞格、闪卡、精简背诵、旧重点迁移、存储容错、连续版检索通过。")
        browser.close()
