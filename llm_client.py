import os

from schemas import TripQuery
from mock_llm import mock_parse_trip_request


def extract_trip_query(text: str) -> TripQuery:
    llm_mode = os.getenv("LLM_MODE", "mock").lower()

    if llm_mode == "mock":
        response = mock_parse_trip_request(text)

        if not response:
            raise ValueError("Unable to understand the trip request")

        return TripQuery.model_validate_json(response)

    raise ValueError(f"Unsupported LLM_MODE: {llm_mode}")