"""Main UserAgent class implementation."""

import random


class UserAgent:
    """A simple UserAgent class that generates fake user agent strings."""

    def __init__(self):
        """Initialize the UserAgent with some sample data."""
        self.browsers = ["chrome", "firefox", "safari", "edge"]
        self.user_agents = {
            "chrome": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0",
            "firefox": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
            "safari": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/605.1.15",
            "edge": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Edge/120.0.0.0",
        }

    def random(self):
        """Return a random user agent string."""
        browser = random.choice(self.browsers)
        return self.user_agents[browser]

    def chrome(self):
        """Return Chrome user agent."""
        return self.user_agents["chrome"]

    def firefox(self):
        """Return Firefox user agent."""
        return self.user_agents["firefox"]
