"""Exercise duplicate protection and public readback without network writes."""

import sys

import pytest

import yt_api_publish as uploader


@pytest.mark.parametrize("existing,privacy,should_insert", [
    (True, "public", False),
    (True, "private", False),
    (False, "public", True),
    (False, "private", True),
])
def test_publish_checks_title_before_insert(monkeypatch, tmp_path, capsys, existing, privacy, should_insert):
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"video")
    description = tmp_path / "caption"
    description.write_text("caption")
    title = "Exact title #Shorts"
    video_id = "VuiATTKfi6o"
    calls = []

    def api_get(session, endpoint, **params):
        calls.append(endpoint)
        if endpoint == "channels":
            return {"items": [{"id": "target", "contentDetails": {"relatedPlaylists": {"uploads": "playlist"}}}]}
        if endpoint == "playlistItems":
            if "pageToken" not in params:
                return {"items": [], "nextPageToken": "next"}
            assert params["pageToken"] == "next"
            snippet = {"title": title if existing else f"{title} other", "resourceId": {"videoId": video_id}}
            return {"items": [{"snippet": snippet}]}
        assert params["id"] == video_id
        return {"items": [{"status": {"privacyStatus": privacy}}]}

    def insert(session, file, upload_title, caption):
        calls.append("insert")
        assert (file, upload_title, caption) == (video, title, "caption")
        return video_id

    monkeypatch.setattr(uploader, "access_token", lambda label: "mock")
    monkeypatch.setattr(uploader, "api_get", api_get)
    monkeypatch.setattr(uploader, "insert_video", insert)
    monkeypatch.setattr(sys, "argv", [
        "yt_api_publish.py", "--label", "ch1", "--account", "@anicca-ai",
        "--file", str(video), "--title", title, "--desc-file", str(description), "--publish",
    ])

    if privacy == "public":
        uploader.main()
        prefix = "EXISTING" if existing else "UPLOADED"
        assert capsys.readouterr().out.strip() == f"{prefix} PUBLIC https://youtube.com/shorts/{video_id}"
    else:
        with pytest.raises(RuntimeError, match="public visibility unconfirmed"):
            uploader.main()
        assert not capsys.readouterr().out
    expected = ["channels", "channels", "playlistItems", "playlistItems"]
    assert calls == expected + (["insert"] if should_insert else []) + ["videos"]


def test_wrong_channel_is_rejected(monkeypatch):
    responses = iter([{"items": [{"id": "target"}]}, {"items": [{"id": "different"}]}])
    monkeypatch.setattr(uploader, "api_get", lambda *args, **kwargs: next(responses))
    with pytest.raises(RuntimeError, match="OAuth token does not resolve"):
        uploader.uploads_playlist(None, "@Impermanence-x4u")
