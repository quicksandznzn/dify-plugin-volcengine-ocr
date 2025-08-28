import base64
from typing import Any
from volcengine.visual.VisualService import VisualService
from dify_plugin import Tool

from collections.abc import Generator
from dify_plugin.entities.tool import ToolInvokeMessage


class OCRGeneralTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        try:
            # Get credentials
            access_key = self.runtime.credentials.get("access_key")
            secret_key = self.runtime.credentials.get("secret_key")

            # Initialize Volcengine SDK directly
            visual_service = VisualService()
            visual_service.set_ak(access_key)
            visual_service.set_sk(secret_key)

            # Get parameters
            image_file = tool_parameters.get("image")
            mode = tool_parameters.get("mode", "default")
            approximate_pixel = tool_parameters.get("approximate_pixel", 0)
            filter_thresh = tool_parameters.get("filter_thresh", 80)
            half_to_full = tool_parameters.get("half_to_full", False)

            if not image_file:
                yield self.create_text_message("Error: No image file provided")
                return

            # Convert image to base64
            image_data = image_file.blob
            image_base64 = base64.b64encode(image_data).decode("utf-8")

            # Call OCR API using SDK directly with additional parameters
            form = {
                "image_base64": image_base64,
                "mode": mode,
                "approximate_pixel": str(approximate_pixel),
                "filter_thresh": str(filter_thresh),
                "half_to_full": "true" if half_to_full else "false",
            }
            result = visual_service.ocr_api("OCRNormal", form)

            code = result.get("code")
            if code != 10000:
                error_msg = result.get("message", "Unknown error")
                yield self.create_text_message(f"Error: {error_msg} (code: {code})")
                return

            # Extract text results from SDK response
            data = result.get("data", {})
            line_texts = data.get("line_texts", [])
            line_rects = data.get("line_rects", [])
            # chars = data.get("chars", [])

            if not line_texts or not any(line_texts):
                yield self.create_text_message("No text detected in the image")
                return

            # Format results with line information
            extracted_text = []
            for i, line_text in enumerate(line_texts):
                if line_text:  # Skip empty lines
                    line_info = {"text": line_text, "line_index": i}
                    if i < len(line_rects):
                        line_info["rect"] = line_rects[i]
                    extracted_text.append(line_info)

            # Return data part as JSON
            yield self.create_json_message(data)

            # Return formatted text result
            full_text = "\n".join([item["text"] for item in extracted_text])
            yield self.create_text_message(full_text)

        except Exception as e:
            yield self.create_text_message(f"Error: {str(e)}")
