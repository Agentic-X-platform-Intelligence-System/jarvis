"""Offline generation contracts and provider request mappings.

No adapter in this module performs network I/O.
"""

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class GenerationInput:
    prompt: str
    image_uri: str
    model: str
    duration: int


class VideoAdapter(Protocol):
    def request(self, item: GenerationInput) -> dict[str, Any]: ...


@dataclass(frozen=True)
class WireRequest:
    """An HTTP request description. Executing it requires a separate transport."""

    method: str
    url: str
    body: dict[str, Any] | None = None
    headers: dict[str, str] | None = None


@dataclass(frozen=True)
class JobUpdate:
    status: str
    reference: str
    outputs: tuple[str, ...] = ()
    error: str | None = None


class ProviderContractError(ValueError):
    """A provider returned an unexpected response."""


class RunwayAdapter:
    """Map image-to-video input to the Runway request body."""

    def request(self, item: GenerationInput) -> dict[str, Any]:
        return {
            "model": item.model,
            "promptImage": item.image_uri,
            "promptText": item.prompt,
            "duration": item.duration,
            "ratio": "1280:720",
        }

    def submission(self, item: GenerationInput) -> WireRequest:
        return WireRequest("POST", "https://api.dev.runwayml.com/v1/image_to_video",
                           self.request(item), {"X-Runway-Version": "2024-11-06"})

    def poll(self, reference: str) -> WireRequest:
        from urllib.parse import quote
        return WireRequest("GET", "https://api.dev.runwayml.com/v1/tasks/" + quote(reference, safe=""),
                           headers={"X-Runway-Version": "2024-11-06"})

    def submitted(self, payload: dict[str, Any]) -> JobUpdate:
        if not payload.get("id"):
            raise ProviderContractError("Missing Runway task ID")
        return JobUpdate("queued", payload["id"])

    def update(self, payload: dict[str, Any]) -> JobUpdate:
        ref = payload.get("id")
        status = {"PENDING": "queued", "THROTTLED": "queued", "RUNNING": "running",
                  "SUCCEEDED": "succeeded", "FAILED": "failed",
                  "CANCELLED": "cancelled"}.get(payload.get("status"))
        if not ref or not status:
            raise ProviderContractError("Invalid Runway task response")
        return JobUpdate(status, ref, tuple(payload.get("output") or ()),
                         payload.get("failure") if status == "failed" else None)


class GoogleVeoAdapter:
    """Map image-to-video input to a Veo prediction request body."""

    def request(self, item: GenerationInput) -> dict[str, Any]:
        import base64

        if not item.image_uri.startswith("data:image/") or ";base64," not in item.image_uri:
            raise ValueError("Veo mapping requires a base64 image data URI")
        header, data = item.image_uri.split(";base64,", 1)
        base64.b64decode(data, validate=True)
        return {
            "instances": [{"prompt": item.prompt, "image": {
                "bytesBase64Encoded": data, "mimeType": header[5:],
            }}],
            "parameters": {"durationSeconds": item.duration, "sampleCount": 1},
        }

    def submission(self, item: GenerationInput, project: str, location: str) -> WireRequest:
        import re
        if (not all(re.fullmatch(r"[a-z0-9-]+", s) for s in (project, location))
                or item.model not in {c["model"] for c in CATALOG if c["provider"] == "google"}):
            raise ValueError("Invalid Google project, location or model")
        url = (f"https://{location}-aiplatform.googleapis.com/v1/projects/{project}"
               f"/locations/{location}/publishers/google/models/{item.model}:predictLongRunning")
        return WireRequest("POST", url, self.request(item))

    def poll(self, reference: str, project: str, location: str, model: str) -> WireRequest:
        import re
        if (not all(re.fullmatch(r"[a-z0-9-]+", s) for s in (project, location))
                or model not in {c["model"] for c in CATALOG if c["provider"] == "google"}):
            raise ValueError("Invalid Google project, location or model")
        url = (f"https://{location}-aiplatform.googleapis.com/v1/projects/{project}"
               f"/locations/{location}/publishers/google/models/{model}:fetchPredictOperation")
        return WireRequest("POST", url, {"operationName": reference})

    def update(self, payload: dict[str, Any]) -> JobUpdate:
        ref = payload.get("name")
        if not ref:
            raise ProviderContractError("Invalid Google operation response")
        if payload.get("error"):
            return JobUpdate("failed", ref, error=str(payload["error"].get("message", "Generation failed")))
        if not payload.get("done"):
            return JobUpdate("running", ref)
        videos = payload.get("response", {}).get("videos", [])
        refs = tuple(v["gcsUri"] for v in videos if v.get("gcsUri"))
        if not refs:
            return JobUpdate("failed", ref, error="No output URI returned")
        return JobUpdate("succeeded", ref, refs)

    def submitted(self, payload: dict[str, Any]) -> JobUpdate:
        if not payload.get("name"):
            raise ProviderContractError("Missing Google operation name")
        return JobUpdate("queued", payload["name"])


class FalAdapter:
    """Map a selected fal image-to-video endpoint to its input body."""

    def request(self, item: GenerationInput) -> dict[str, Any]:
        return {"prompt": item.prompt, "image_url": item.image_uri, "duration": str(item.duration)}

    def submission(self, item: GenerationInput) -> WireRequest:
        validate_generation("fal", item.model, item.duration)
        return WireRequest("POST", "https://queue.fal.run/" + item.model, self.request(item))

    def poll(self, reference: str, model: str) -> WireRequest:
        from urllib.parse import quote
        if model not in {c["model"] for c in CATALOG if c["provider"] == "fal"}:
            raise ValueError("Unsupported fal model")
        return WireRequest("GET", f"https://queue.fal.run/{model}/requests/{quote(reference, safe='')}/status")

    def result(self, reference: str, model: str) -> WireRequest:
        return WireRequest("GET", self.poll(reference, model).url.removesuffix("/status"))

    def submitted(self, payload: dict[str, Any]) -> JobUpdate:
        if not payload.get("request_id"):
            raise ProviderContractError("Missing fal request ID")
        return JobUpdate("queued", payload["request_id"])

    def update(self, payload: dict[str, Any], reference: str) -> JobUpdate:
        status = {"IN_QUEUE": "queued", "IN_PROGRESS": "running",
                  "COMPLETED": "completed"}.get(payload.get("status"))
        if not status:
            raise ProviderContractError("Invalid fal status response")
        return JobUpdate(status, reference)

    def result_update(self, payload: dict[str, Any], reference: str) -> JobUpdate:
        url = payload.get("video", {}).get("url")
        if not url:
            return JobUpdate("failed", reference, error="No video returned")
        return JobUpdate("succeeded", reference, (url,))


ADAPTERS: dict[str, VideoAdapter] = {
    "runway": RunwayAdapter(),
    "google": GoogleVeoAdapter(),
    "fal": FalAdapter(),
}

# These are demo capabilities, not promises of live model availability.
CATALOG = [
    {"provider": "runway", "model": "gen4_turbo", "durations": [5, 10]},
    {"provider": "google", "model": "veo-3.1-generate-001", "durations": [4, 6, 8]},
    {"provider": "fal", "model": "fal-ai/kling-video/v3/standard/image-to-video", "durations": [5, 10]},
    {"provider": "fal", "model": "bytedance/seedance-2.0/image-to-video", "durations": [5, 10]},
]


def validate_generation(provider: str, model: str, duration: int) -> None:
    if not any(c["provider"] == provider and c["model"] == model and duration in c["durations"]
               for c in CATALOG):
        raise ValueError("Unsupported provider, model or duration")
