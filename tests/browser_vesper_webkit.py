"""Exercise the mobile coat picker in the WebKit release job."""
from tests.avatar_integration_support import baseline_server
from tests.test_vesper_final_form import check_vesper_owner


def test_copper_coat_mobile(baseline_server, app_mod):
    check_vesper_owner(baseline_server, app_mod, "webkit", capture="test-results/vesper-webkit.png")
