import datetime

def parse_llm_error(error_msg: str, model_name: str = "Unknown") -> dict:
    """
    Parses raw LLM or system exception strings into a highly readable UI structure.
    """
    error_str = str(error_msg).upper()
    
    # Base structure
    extracted = {
        "title": "System Error Encountered",
        "model": model_name,
        "explanation": "An unexpected application error occurred while processing your request.",
        "fixes": ["Check your system logs for detailed connection issues.", "Restart the application if the issue persists."],
        "links": ["[Streamlit Documentation](https://docs.streamlit.io/)"],
        "timestamp": datetime.datetime.now().strftime("%I:%M:%S %p")
    }

    if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "RATE LIMIT" in error_str.upper():
        extracted["title"] = "Rate Limit Exceeded"
        extracted["explanation"] = "You have hit the API generation quota or requests per minute limit."
        extracted["fixes"] = [
            "Wait 30-60 seconds and retry your command.",
            "Reduce the frequency of repeated requests.",
            "Check your Google API Billing/Quota dashboard."
        ]
        extracted["links"] = ["[Gemini Rate Limits Docs](https://ai.google.dev/gemini-api/docs/rate-limits)"]

    elif "401" in error_str or "UNAUTHENTICATED" in error_str or "API_KEY_INVALID" in error_str:
        extracted["title"] = "Authentication Failed"
        extracted["explanation"] = "The provided GEMINI_API_KEY is invalid or missing entirely."
        extracted["fixes"] = [
            "Ensure the .env file has standard UNIX encoding.",
            "Verify your GEMINI_API_KEY string is exactly correct.",
            "Restart the python application to flush environment cache."
        ]
        extracted["links"] = ["[Get a Gemini API Key](https://aistudio.google.com/app/apikey)"]
        
    elif "404" in error_str or "NOT FOUND" in error_str or "NOT_FOUND" in error_str:
        extracted["title"] = "Model / Endpoint Not Found"
        extracted["explanation"] = f"The requested model route was rejected by the server."
        extracted["fixes"] = [
            "Ensure the model string (e.g. gemini-2.0-flash) is typed correctly.",
            "Ensure your specific API key has Early Access to the model if it's new."
        ]
        extracted["links"] = ["[Gemini Available Models](https://ai.google.dev/gemini-api/docs/models/gemini)"]

    elif "500" in error_str or "INTERNAL" in error_str or "SERVER ERROR" in error_str:
        extracted["title"] = "Internal Server Error"
        extracted["explanation"] = "The remote generation server experienced a severe internal fault."
        extracted["fixes"] = [
            "This is usually a temporary outage on Google's end.",
            "Wait a few minutes and try the request again."
        ]
        extracted["links"] = ["[Google Cloud Status](https://status.cloud.google.com/)"]

    return extracted
