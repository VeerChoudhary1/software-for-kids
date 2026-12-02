
import re
import webbrowser
import ipaddress

from urllib.parse import urlparse, quote_plus


class WebsiteAutomation:

    # Common websites and their official addresses.
    WEBSITE_ALIASES = {
        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "wikipedia": "https://www.wikipedia.org",
        "instagram": "https://www.instagram.com",
        "facebook": "https://www.facebook.com",
        "whatsapp": "https://web.whatsapp.com",
        "gmail": "https://mail.google.com",
        "google maps": "https://maps.google.com",
        "google drive": "https://drive.google.com",
        "google classroom": "https://classroom.google.com",
        "github": "https://github.com",
        "stackoverflow": "https://stackoverflow.com",
        "reddit": "https://www.reddit.com",
        "netflix": "https://www.netflix.com",
        "amazon": "https://www.amazon.com",
        "microsoft": "https://www.microsoft.com",
        "chatgpt": "https://chatgpt.com",
        "canva": "https://www.canva.com",
        "spotify": "https://open.spotify.com",
        "linkedin": "https://www.linkedin.com",
        "bbc": "https://www.bbc.com",
        "national geographic": "https://www.nationalgeographic.com",
        "khan academy": "https://www.khanacademy.org",
        "coursera": "https://www.coursera.org",
        "duolingo": "https://www.duolingo.com",
    }

    # Basic restrictions. This is not a complete web filter.
    BLOCKED_TERMS = {
        "porn",
        "pornography",
        "xxx",
        "adult content",
        "casino",
        "gambling",
        "betting",
        "online betting",
    }

    BLOCKED_DOMAINS = {
        "pornhub.com",
        "xvideos.com",
        "xnxx.com",
        "redtube.com",
        "bet365.com",
    }

    def __init__(self):
        pass

    @staticmethod
    def normalize(text):

        text = str(text).lower().strip()
        text = re.sub(r"[^a-z0-9 .:/_-]", "", text)

        return " ".join(text.split())

    def is_blocked(self, value):

        value = str(value).lower()

        # Check blocked terms.
        for term in self.BLOCKED_TERMS:

            if term in value:
                return True

        # Check the domain and its subdomains.
        try:

            parsed = urlparse(value)

            hostname = (parsed.hostname or "").lower()

            for domain in self.BLOCKED_DOMAINS:

                if (
                    hostname == domain
                    or hostname.endswith("." + domain)
                ):
                    return True

        except Exception:
            pass

        return False

    def validate_url(self, value):

        value = str(value).strip()

        # Add HTTPS when the user provides a domain without a scheme.
        if not re.match(r"^https?://", value, re.IGNORECASE):

            if value.lower().startswith(("javascript:", "file:", "data:")):
                return None

            value = "https://" + value

        try:

            parsed = urlparse(value)

            if parsed.scheme not in {"http", "https"}:
                return None

            if not parsed.hostname:
                return None

            # Do not allow embedded usernames or passwords.
            if parsed.username or parsed.password:
                return None

            hostname = parsed.hostname.lower()

            if hostname == "localhost":
                return None

            # Reject private and local IP addresses.
            try:

                ip = ipaddress.ip_address(hostname)

                if not ip.is_global:
                    return None

            except ValueError:
                pass

            return value

        except Exception:

            return None

    def open_in_browser(self, url):

        try:

            opened = webbrowser.open_new_tab(url)

            if opened:

                return {
                    "success": True,
                    "message": "Opening the website in your browser."
                }

            return {
                "success": False,
                "message": (
                    "I could not open the browser. "
                    "Please check your default browser settings."
                )
            }

        except Exception as error:

            print("Browser opening error:", repr(error))

            return {
                "success": False,
                "message": "Something went wrong while opening the website."
            }

    def open_website(self, requested_website):

        requested_website = str(requested_website).strip()

        if not requested_website:

            return {
                "success": False,
                "message": "Which website would you like me to open?"
            }

        normalized = self.normalize(requested_website)

        if not normalized:

            return {
                "success": False,
                "message": "Please provide a valid website name."
            }

        # Check blocked content before opening or searching.
        if self.is_blocked(normalized):

            return {
                "success": False,
                "message": (
                    "I cannot open that website. "
                    "Please choose a safe website."
                )
            }

        # 1. Check known website names.
        if normalized in self.WEBSITE_ALIASES:

            url = self.WEBSITE_ALIASES[normalized]

            return self.open_in_browser(url)

        # 2. Check whether the input is already a URL.
        looks_like_url = (
            normalized.startswith("http://")
            or normalized.startswith("https://")
            or (
                " " not in normalized
                and "." in normalized
            )
        )

        if looks_like_url:

            url = self.validate_url(requested_website)

            if not url:

                return {
                    "success": False,
                    "message": (
                        "I could not verify that website address. "
                        "Please check the URL."
                    )
                }

            if self.is_blocked(url):

                return {
                    "success": False,
                    "message": "I cannot open that website."
                }

            return self.open_in_browser(url)

        # 3. Unknown website name: open SafeSearch results.
        if self.is_blocked(normalized):

            return {
                "success": False,
                "message": "I cannot search for that content."
            }

        search_url = (
            "https://www.google.com/search?q="
            + quote_plus(requested_website)
            + "&safe=active"
        )

        result = self.open_in_browser(search_url)

        if result["success"]:

            result["message"] = (
                f"I couldn't identify an exact website for "
                f"{requested_website}, so I opened safe search results."
            )

        return result
