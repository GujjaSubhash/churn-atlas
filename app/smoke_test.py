"""Run from the project root with: python -m app.smoke_test."""

from pathlib import Path
from io import BytesIO
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest
from streamlit.runtime.media_file_manager import MediaFileManager


def check_dashboard():
    app_path = Path(__file__).parent / "streamlit_app.py"
    app = AppTest.from_file(str(app_path), default_timeout=60).run()
    pages = ["Segments", "Model performance", "Churn drivers", "Score a customer", "At-risk customers"]
    for page in pages:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, [error.message for error in app.exception]
        if page == "Score a customer":
            app.button[0].click().run()
            assert not app.exception, [error.message for error in app.exception]
            assert any("Calibrated churn score:" in item.value for item in app.markdown)
            unknown = next(item for item in app.checkbox if item.label == "Total charges are unknown")
            unknown.check().run()
            app.button[0].click().run()
            assert not app.exception, [error.message for error in app.exception]
        print(f"PASS: {page}")
    stored_files = []
    original_add = MediaFileManager.add

    def capture_download(manager, *args, **kwargs):
        url = original_add(manager, *args, **kwargs)
        if kwargs.get("is_for_static_download"):
            stored_files.append(manager.read_file(url.rsplit("/", 1)[-1]))
        return url

    # Verify the actual bytes registered for download, not a separate CSV implementation.
    with patch.object(MediaFileManager, "add", capture_download):
        app.run()
    assert not app.exception and stored_files
    exported = pd.read_csv(BytesIO(stored_files[-1].content))
    pd.testing.assert_frame_equal(exported, app.dataframe[0].value.reset_index(drop=True))
    assert len(exported) == 25 and exported["Model score"].is_monotonic_decreasing
    assert app.get("download_button")[0].proto.url.endswith(".csv")
    print("PASS: registered CSV download matches displayed customers")
    app.sidebar.radio[0].set_value("Segments").run()
    app.multiselect[0].set_value([]).run()
    assert not app.exception and len(app.info) > 0
    app.sidebar.radio[0].set_value("At-risk customers").run()
    app.multiselect[0].set_value([]).run()
    assert not app.exception and len(app.info) > 0
    print("PASS: missing charges and empty-filter recovery")


if __name__ == "__main__":
    check_dashboard()
