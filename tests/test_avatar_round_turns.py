"""Check painted silhouettes as well as the actual browser movement."""
from contextlib import closing
from pathlib import Path

import pytest
from PIL import Image, ImageChops
from playwright.sync_api import expect, sync_playwright

import storage as st
from tests.avatar_integration_support import baseline_server
from tests.test_honey_farmdog import earn_weekly_breaks


PLANTS = ("plant", "cactus", "bonsai", "sunflower", "fern", "mushroom", "succulent")
YOUNG = ("cat", "dog", "bird", "turtle", "fish", "dolphin")


def test_plant_turns_keep_their_volume():
    root = Path(__file__).parents[1] / "static/avatars/turns"
    for kind in PLANTS:
        sheets = sorted(root.glob(f"{kind}-*.webp"))
        assert len(sheets) == 8  # six young stages and both mature forms
        assert all(root.joinpath(f"{kind}-{s}.webp") in sheets for s in range(1, 7))
        for path in sheets:
            with Image.open(path) as strip:
                assert strip.size == (61*168, 196)
                frames = [strip.crop((i*168, 0, (i+1)*168, 196)) for i in range(61)]
            # Exclude the pot when checking foliage and the shadow when checking the pot.
            for top, bottom, ratio in [(0, 146, .42), (162, 178, .95)]:
                widths = []
                for frame in frames:
                    band = frame.getchannel("A").crop((0, top, 168, bottom))
                    box = band.point(lambda a: 255 if a > 160 else 0).getbbox()
                    assert box, path
                    assert 0 < box[0] < box[2] < 168, path
                    widths.append(box[2] - box[0])
                assert min(widths) > ratio * widths[0], path
            for a, b in [(0, 30), (15, 45)]:
                diff = ImageChops.difference(frames[a].convert("RGB"), frames[b].convert("RGB"))
                assert diff.convert("L").point(lambda v: 255 if v > 25 else 0).histogram()[255] > 50, path
            assert frames[0].getchannel("A").tobytes() == frames[-1].getchannel("A").tobytes(), path


ANIMAL_FORMS = {
    "cat": ("ochre", "sable"), "dog": ("farmdog", "spaniel"),
    "rabbit": ("cream", "chestnut"), "bird": ("cloverfan", "tideplume"),
    "turtle": ("ambervault", "jadestream"), "bat": ("plum", "copper"),
    "fish": ("marigold", "moonveil"), "dolphin": ("suncrest", "duskwake"),
}


def test_animal_rotation_silhouettes_and_seam():
    root = Path(__file__).parents[1] / "static/avatars/orbits"
    for kind, coats in ANIMAL_FORMS.items():
        for variant in [*range(1, 7), *coats]:
            path = root / f"{kind}-{variant}.webp"
            with Image.open(path) as sheet:
                assert sheet.size == (61*168, 196)
                frames = [sheet.crop((x, 0, x+168, 196)) for x in range(0, sheet.width, 168)]
            widths, areas = [], []
            for frame in frames:
                # Count solid body pixels, excluding the stationary water and shadow.
                mask = frame.getchannel("A").point(lambda a: 255 if a > 160 else 0)
                box = mask.getbbox()
                assert box and 0 < box[0] < box[2] < 168, path
                widths.append(box[2]-box[0])
                areas.append(mask.histogram()[255])
            # Tail-on swimmers are round but much shorter than their side views.
            assert min(widths) >= 24 and min(widths) > max(widths)*.25, path
            assert min(areas) > max(areas)*.22, path
            for a, b in [(0, 30), (15, 45)]:
                diff = ImageChops.difference(frames[a].convert("RGB"), frames[b].convert("RGB"))
                assert diff.convert("L").point(lambda v: 255 if v > 25 else 0).histogram()[255] > 400, path
            assert frames[0].getchannel("A").tobytes() == frames[-1].getchannel("A").tobytes(), path


def test_turn_controls_and_reversals(app_mod, baseline_server):
    origin, _, _ = baseline_server
    macro = app_mod.templates.env.get_template("_avatars.html").module
    cards = [(k, 7, "") for k in PLANTS] + [(k, 4, "") for k in YOUNG]
    cards += [(k, 7, forms[1]) for k, forms in ANIMAL_FORMS.items()]
    html = '<!doctype html>' + str(macro.avatar_defs())
    html += '<main style="display:grid;grid-template-columns:repeat(7,1fr)">'
    for kind, stage, coat in cards:
        avatar = macro.avatar(kind, stage, size=100, interactive=True, care=True, drag=True,
                              preferences=dict(mode="none", items=[], coat=coat))
        html += f'<div class="av-play">{avatar}</div>'
    html += '</main>'
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1500, "height": 1000})
        page.add_init_script("Date.prototype.getHours=()=>12")
        page.route(origin + "/turns", lambda route: route.fulfill(content_type="text/html", body=html))
        page.goto(origin + "/turns")
        page.wait_for_function("n=>document.querySelectorAll('.av-turn-btn:enabled').length===n", arg=len(cards))
        for kind, forms in ANIMAL_FORMS.items():
            image = page.locator(f'.avwrap[data-kind="{kind}"][data-stage="7"] .companion-orbit image')
            assert image.get_attribute("href") == f"/static/avatars/orbits/{kind}-{forms[1]}.webp"
        page.evaluate("""() => {
            for (const w of document.querySelectorAll('.avwrap')) {
                clearTimeout(w._avIdleT);
                clearTimeout(w._avRoamT);
            }
            document.querySelectorAll('.av-turn-btn').forEach(btn=>btn.click());
        }""")
        views = page.locator(".companion-orbit").evaluate_all("""els => els.map(el => {
            const a = el.getAnimations().find(a => a.animationName==='companion-circle');
            a.pause();
            return [0,.5,1].map(t => {
                a.currentTime=t*a.effect.getTiming().duration;
                return [getComputedStyle(el.nextElementSibling).visibility,
                        new DOMMatrix(getComputedStyle(el.querySelector('image')).transform).e];
            });
        })""")
        assert views == [[["hidden", 0], ["hidden", -3600], ["hidden", -7200]]] * len(cards)
        page.locator('.avwrap[data-kind="turtle"][data-stage="7"] .av-hide-btn').click()
        assert page.locator('.avwrap[data-kind="turtle"][data-stage="7"] .companion-orbit:visible').count() == 0
        young = page.locator('.avwrap[data-stage="4"]')
        poses = young.evaluate_all("""els => {
            for (const w of els) w.querySelector('.av-play-btn').dispatchEvent(
                new KeyboardEvent('keydown', {key:'ArrowLeft', bubbles:true}));
            return els.map(w => {
                const body=w.querySelector('.av-body');
                const a=body.getAnimations().find(a=>a.transitionProperty?.startsWith('--'));
                a.pause();
                a.currentTime=a.effect.getTiming().duration/2;
                const front=w.querySelector('.swim-front,.turtle-far-eye');
                return [w.dataset.travelFacing, w.querySelector('.avmove').getCTM().a,
                        front ? getComputedStyle(front).opacity : getComputedStyle(body).getPropertyValue('--compass')];
            });
        }""")
        assert len(poses) == 6
        for i, (side, scale, value) in enumerate(poses):
            assert side == "left" and scale > .7
            assert abs(float(value) - (1 if i >= 3 else -.5)) < .01
        page.evaluate("""() => {
            window.cat=document.querySelector('.avwrap[data-stage="7"][data-kind="cat"]');
            window.framesSeen=[];
            const frames=cat.querySelector('.cat-frames');
            new MutationObserver(()=>{
                const [x,y]=frames.getAttribute('viewBox').split(' ').map(Number);
                framesSeen.push(y/140*8+x/120);
            }).observe(frames, {attributeFilter:['viewBox']});
            cat._catMotion.face(1);
            cat.classList.add('av-do-trot');
        }""")
        page.wait_for_function("framesSeen.includes(10)")
        page.evaluate("framesSeen.length=0;cat._catMotion.face(-1)")
        page.wait_for_function("framesSeen.includes(10)")
        assert page.evaluate("framesSeen.filter(i=>i>=60)") == [86, 82, 78, 74, 70, 66, 62]
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_function("!document.querySelector('.av-do-turn')")
        assert page.locator(".av-turn-btn:visible,.companion-orbit:visible").count() == 0
        browser.close()


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_swimmer_turn_and_explore_on_mobile(app_mod, baseline_server):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn, sync_playwright() as pw:
        earn_weekly_breaks(conn, uid, 70)
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1');Date.prototype.getHours=()=>12")
        page = context.new_page()
        for kind in ("fish", "dolphin"):
            st.set_user_avatar(conn, uid, kind, "Fin")
            page.goto(origin + "/wellness")
            card = page.locator(f'.avwrap[data-interactive][data-kind="{kind}"][data-stage="7"]')
            turn = card.get_by_role("button", name="Turn around")
            orbit = card.locator(".companion-orbit")
            explore = card.locator(".av-explore-btn")
            card.locator(".av-play-btn").press("ArrowLeft")
            turn.tap()
            expect(orbit).to_be_visible()
            expect(orbit).to_have_attribute("transform", "translate(120 0) scale(-1 1)")
            explore.tap()
            expect(turn).to_be_hidden()
            expect(page.locator(".av-explore-pet .avstage")).to_be_visible()
            explore.tap()
            expect(turn).to_be_visible()
            turn.tap()
            expect(orbit).to_be_visible()
            expect(orbit).to_be_hidden()
            expect(card.locator(".avstage")).to_be_visible()
        browser.close()
