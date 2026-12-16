"""Spot feedback #241: on a phone the availability grid collapsed to a narrow block (app.css makes tables scroll
under 640px), so its date caption wrapped in a 145px column. The single-day grid stays a full-width table."""
from tests.test_appearance_browser import seasonal_browser, page_for      # noqa: F401


def test_phone_grid_and_caption_span_the_board(seasonal_browser, viewer):
    context, page = page_for(seasonal_browser, viewer, viewport={'width': 390, 'height': 900})
    try:
        page.goto('http://testserver/rooms')
        board, grid, caption = page.evaluate("""()=>{const t=document.querySelector('.rm-board table.rm-grid');
            return [t.closest('.rm-board').getBoundingClientRect().width, t.getBoundingClientRect().width,
                    t.querySelector('caption').getBoundingClientRect()]}""")
        assert abs(grid - board) < 2 and abs(caption['width'] - board) < 2
        assert caption['height'] < 40                                    # one line, not wrapped
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    finally:
        context.close()
