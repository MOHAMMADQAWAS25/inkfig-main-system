class WorkTypeNotFoundError(Exception):
    pass


class WorkTypeGroupNotFoundError(Exception):
    pass


class WorkTypeGroupPermissionError(Exception):
    pass


class WorkTypeGroupNotEmptyError(Exception):
    pass


class WorkSearchUnavailableError(Exception):
    pass


class WorkNotFoundError(Exception):
    pass


class UnsupportedWorkFileError(Exception):
    pass


class WorkImageTooLargeError(UnsupportedWorkFileError):
    detail = "Artwork images must not exceed 25 megapixels. Resize the image and try again."


class WorkImageTooSmallError(Exception):
    pass


class InvalidWorkVideoError(Exception):
    pass


class WorkVideoPosterRequiredError(Exception):
    pass


class WorkVideoIndexUnavailableError(Exception):
    pass


class StorageUploadError(Exception):
    pass


class StorageDeleteError(Exception):
    pass


class PhotoPublicationInProgressError(Exception):
    pass


class VideoPublicationInProgressError(Exception):
    pass
