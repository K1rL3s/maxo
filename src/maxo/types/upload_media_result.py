from maxo.errors import AttributeIsEmptyError
from maxo.omit import Omittable, Omitted, is_defined
from maxo.types.base import MaxoType
from maxo.types.photo_token import PhotoToken


# Самодельный объект для UploadMedia
# https://dev.max.ru/docs-api/methods/POST/uploads
class UploadMediaResult(MaxoType):
    token: Omittable[str] = Omitted()
    photos: Omittable[dict[str, PhotoToken]] = Omitted()
    file_id: Omittable[int] = Omitted()
    """Идентификатор файла из поля `fileId` ответа на загрузку"""

    @property
    def last_token(self) -> str:
        if is_defined(self.token):
            return self.token
        if is_defined(self.photos) and self.photos:
            return next(reversed(self.photos.values())).token

        raise AttributeIsEmptyError(obj=self, attr="token")

    @property
    def unsafe_file_id(self) -> int:
        if is_defined(self.file_id):
            return self.file_id

        raise AttributeIsEmptyError(obj=self, attr="file_id")

    @property
    def unsafe_photos(self) -> dict[str, PhotoToken]:
        if is_defined(self.photos):
            return self.photos

        raise AttributeIsEmptyError(obj=self, attr="photos")

    @property
    def unsafe_token(self) -> str:
        if is_defined(self.token):
            return self.token

        raise AttributeIsEmptyError(obj=self, attr="token")
