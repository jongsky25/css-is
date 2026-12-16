"""Check painted silhouettes as well as the actual browser movement."""
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

from tests.avatar_integration_support import baseline_server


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


def test_turn_controls_and_reversals(app_mod, baseline_server):
    origin, _, _ = baseline_server
    macro = app_mod.templates.env.get_template("_avatars.html").module
    cards = [(k, 7) for k in PLANTS] + [(k, 4) for k in YOUNG] + [("cat", 7)]
    html = '<!doctype html>' + str(macro.avatar_defs())
    html += '<main style="display:grid;grid-template-columns:repeat(7,1fr)">'
    for kind, stage in cards:
        avatar = macro.avatar(kind, stage, size=100, interactive=True, care=True, drag=True,
                              preferences=dict(mode="none", items=[]))
        html += f'<div class="av-play">{avatar}</div>'
    html += '</main>'
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1500, "height": 1000})
        page.add_init_script("Date.prototype.getHours=()=>12")
        page.route(origin + "/turns", lambda route: route.fulfill(content_type="text/html", body=html))
        page.goto(origin + "/turns")
        page.wait_for_function("document.querySelectorAll('.av-turn-btn:enabled').length===7")
        page.evaluate("""() => {
            for (const w of document.querySelectorAll('.avwrap')) {
                clearTimeout(w._avIdleT);
                clearTimeout(w._avRoamT);
            }
            document.querySelectorAll('.av-turn-btn').forEach(btn=>btn.click());
        }""")
        views = page.locator(".plant-orbit").evaluate_all("""els => els.map(el => {
            const a = el.getAnimations().find(a => a.animationName==='plant-circle');
            a.pause();
            return [0,.5,1].map(t => {
                a.currentTime=t*a.effect.getTiming().duration;
                return [getComputedStyle(el.nextElementSibling).visibility,
                        new DOMMatrix(getComputedStyle(el.querySelector('image')).transform).e];
            });
        })""")
        assert views == [[["hidden", 0], ["hidden", -3600], ["hidden", -7200]]] * 7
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
        assert page.locator(".av-turn-btn:visible,.plant-orbit:visible").count() == 0
        browser.close()
