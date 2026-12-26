from unihttp.http import UploadFile

from maxo.bot.methods.upload.upload_media import UploadMedia
from maxo.serialization import get_retort


def test_upload_media_sends_file_in_data_part() -> None:
    method = UploadMedia(
        upload_url="https://upload.example/file",
        file=UploadFile(file=b"video", filename="video.mp4", content_type="video/mp4"),
    )

    request = method.build_http_request(get_retort())

    assert request.file == {"data": ("video.mp4", b"video", "video/mp4")}
