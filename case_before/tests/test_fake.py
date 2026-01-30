"""Tests for fake_useragent module."""

from fake_useragent import UserAgent


def test_user_agent_creation():
    """Test that UserAgent can be instantiated."""
    ua = UserAgent()
    assert ua is not None


def test_random_user_agent():
    """Test that random() returns a user agent string."""
    ua = UserAgent()
    result = ua.random()
    assert result is not None
    assert isinstance(result, str)
    assert len(result) > 0


def test_chrome_user_agent():
    """Test that chrome() returns a Chrome user agent."""
    ua = UserAgent()
    result = ua.chrome()
    assert "Chrome" in result


def test_firefox_user_agent():
    """Test that firefox() returns a Firefox user agent."""
    ua = UserAgent()
    result = ua.firefox()
    assert "Firefox" in result
