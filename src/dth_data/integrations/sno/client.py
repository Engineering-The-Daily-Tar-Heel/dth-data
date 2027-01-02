from itertools import batched
from types import TracebackType
from typing import Self

import httpx
from pydantic import TypeAdapter, ValidationError

from dth_data.exceptions import (
    APIRequestError,
    APITimeoutError,
    ArticleNotFoundError,
    InvalidResponseError,
    MissingArticlesError,
)
from dth_data.models import Article, ArticleSummary

from .parser import parse_article, parse_article_summary
from .schemas import SNOArticle

_ARTICLE_LIST_ADAPTER = TypeAdapter(list[SNOArticle])
_MAX_POSTS_PER_PAGE_ = 100

class SNOClient:
    def __init__(
        self,
        *,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url="https://dailytarheel.com/wp-json/wp/v2/",
            timeout=15.0,
            follow_redirects=True,
            transport=transport,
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

    def _query_posts(
        self,
        params: dict[str, str | int],
    ) -> list[SNOArticle]:
        response = self._request(
            "posts",
            params={
                **params,
                "_embed": "wp:featuredmedia,wp:term",
            },
        )

        try:
            return _ARTICLE_LIST_ADAPTER.validate_json(
                response.content
            )
        except ValidationError as error:
            raise InvalidResponseError(
                "Invalid SNO posts response"
            ) from error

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
    
    def _fetch_articles(
        self,
        article_ids: list[int],
        *,
        strict: bool = True,
    ) -> dict[int, SNOArticle]:
        unique_ids = list(dict.fromkeys(article_ids))

        articles: dict[int, SNOArticle] = {}


        for batch in batched(unique_ids, _MAX_POSTS_PER_PAGE_):
            results = self._query_posts(
                {
                    "include": ",".join(map(str, batch)),
                    "orderby": "include",
                    "per_page": len(batch),
                }
            )

            for article in results:
                articles[article.id] = article

        if strict:
            missing_ids = [
                article_id
                for article_id in unique_ids
                if article_id not in articles
            ]

            if missing_ids:
                raise MissingArticlesError(missing_ids)

        return articles
    def _fetch_latest_articles(
        self,
        *,
        limit: int = 10,
        page: int = 1,
    ) -> list[SNOArticle]:
        if not 1 <= limit <= _MAX_POSTS_PER_PAGE_:
            raise ValueError(
                f"limit must be between 1 and {_MAX_POSTS_PER_PAGE_}"
            )

        if page < 1:
            raise ValueError("page must be at least 1")

        return self._query_posts(
            {
                "per_page": limit,
                "page": page,
                "orderby": "date",
                "order": "desc",
                "status": "publish",
            }
        )

    def get_articles(
        self,
        article_ids: list[int],
        *,
        strict: bool = True,
    ) -> dict[int, Article]:
        articles = self._fetch_articles(
            article_ids,
            strict=strict,
        )

        return {
            article_id: parse_article(article)
            for article_id, article in articles.items()
        }

    def get_article_summaries(
        self,
        article_ids: list[int],
        *,
        strict: bool = True,
    ) -> dict[int, ArticleSummary]:
        articles = self._fetch_articles(
            article_ids,
            strict=strict,
        )

        return {
            article_id: parse_article_summary(article)
            for article_id, article in articles.items()
        }

    def get_latest_articles(
        self,
        *,
        limit: int = 10,
        page: int = 1,
    ) -> list[Article]:
        articles = self._fetch_latest_articles(
            limit=limit,
            page=page,
        )

        return [
            parse_article(article)
            for article in articles
        ]

    def get_latest_article_summaries(
        self,
        *,
        limit: int = 10,
        page: int = 1,
    ) -> list[ArticleSummary]:
        articles = self._fetch_latest_articles(
            limit=limit,
            page=page,
        )

        return [
            parse_article_summary(article)
            for article in articles
        ]

