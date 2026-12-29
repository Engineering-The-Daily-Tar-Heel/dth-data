from types import TracebackType
from typing import Self

import httpx
from pydantic import ValidationError

from dth_data.exceptions import (
    APIRequestError,
    APITimeoutError,
    ArticleNotFoundError,
    InvalidResponseError,
)
from dth_data.models import Article, ArticleSummary

from .parser import parse_article, parse_article_summary
from .schemas import SNOArticle


class SNOClient:
    def __init__(
        self,
        base_url: str = "https://dailytarheel.com/wp-json/wp/v2/",
        timeout: float = 15.0,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            timeout=timeout,
            follow_redirects=True,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _request(
    self,
    endpoint: str,
    params: dict[str, str | int],
    ) -> httpx.Response:
        try:
            response = self._client.get(
                endpoint,
                params=params,
            )

            response.raise_for_status()

            return response

        except httpx.TimeoutException as error:
            raise APITimeoutError(
                f"Request timed out for {endpoint}"
            ) from error

        except httpx.HTTPStatusError as error:
            raise APIRequestError(
                message=f"Failed to retrieve {endpoint}",
                status_code=error.response.status_code,
            ) from error

        except httpx.RequestError as error:
            raise APIRequestError(
                message=f"Network error retrieving {endpoint}"
            ) from error

    def _fetch_article(self, article_id: int) -> SNOArticle:
        try:
            response = self._request(
                f"posts/{article_id}",
                params={"_embed": "wp:featuredmedia,wp:term"},
            )

        except APIRequestError as error:
            if error.status_code == 404:
                raise ArticleNotFoundError(article_id) from error

            raise

        try:
            return SNOArticle.model_validate_json(response.content)

        except ValidationError as error:
            raise InvalidResponseError(
                f"Invalid SNO response for article {article_id}"
            ) from error

    def get_article(self, article_id: int) -> Article:
        data = self._fetch_article(article_id)
        return parse_article(data)


    def get_article_summary(self, article_id: int) -> ArticleSummary:
        data = self._fetch_article(article_id)
        return parse_article_summary(data)