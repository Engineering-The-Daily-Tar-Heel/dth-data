class DTHDataError(Exception):
    """Base exception for the DTH data library."""


class APIRequestError(DTHDataError):
    """An external API request failed."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
    ) -> None:
        self.status_code = status_code
        super().__init__(message)


class APITimeoutError(APIRequestError):
    """An external API request timed out."""

    def __init__(self, message: str = "API request timed out") -> None:
        super().__init__(message)


class ArticleNotFoundError(APIRequestError):
    """The requested article could not be found."""

    def __init__(self, article_id: int) -> None:
        self.article_id = article_id
        super().__init__(
            message=f"Article {article_id} not found",
            status_code=404,
        )


class InvalidResponseError(DTHDataError):
    """An API response failed validation."""