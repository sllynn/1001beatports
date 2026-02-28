from beatports.matcher import normalize, _simplify_query, _validate_match
from beatports.models import BeatportTrack, ScrapedTrack


class TestNormalize:
    def test_strips_accents(self):
        assert normalize("Röyksopp") == "Royksopp"
        assert normalize("Beyoncé") == "Beyonce"
        assert normalize("Ásgeir") == "Asgeir"

    def test_preserves_plain_ascii(self):
        assert normalize("Daft Punk") == "Daft Punk"

    def test_handles_empty_string(self):
        assert normalize("") == ""


class TestSimplifyQuery:
    def test_strips_feat_clause(self):
        result = _simplify_query("Calvin Harris feat. Rihanna", "This Is What You Came For")
        assert "Rihanna" not in result
        assert "Calvin Harris" in result

    def test_strips_ft_dot(self):
        result = _simplify_query("Disclosure ft. Sam Smith", "Latch")
        assert "Sam Smith" not in result
        assert "Disclosure" in result

    def test_strips_remix_parenthetical(self):
        result = _simplify_query("Bicep", "Glue (Denis Sulta Remix)")
        assert "Denis Sulta" not in result
        assert "Glue" in result

    def test_strips_edit_bracket(self):
        result = _simplify_query("Artist", "Track [Club Edit]")
        assert "Club Edit" not in result
        assert "Track" in result

    def test_normalizes_accents(self):
        result = _simplify_query("Röyksopp", "What Else Is There")
        assert "Royksopp" in result

    def test_no_change_for_simple_input(self):
        result = _simplify_query("Bicep", "Glue")
        assert result == "Bicep Glue"


class TestValidateMatch:
    def test_matching_artist(self):
        scraped = ScrapedTrack(1, "Bicep", "Glue")
        bp = BeatportTrack(123, "Glue", ["Bicep"], "Original Mix")
        assert _validate_match(scraped, bp) is True

    def test_no_matching_artist(self):
        scraped = ScrapedTrack(1, "Bicep", "Glue")
        bp = BeatportTrack(123, "Glue", ["Totally Different Artist"], "Original Mix")
        assert _validate_match(scraped, bp) is False

    def test_partial_artist_match(self):
        scraped = ScrapedTrack(1, "Calvin Harris", "Summer")
        bp = BeatportTrack(456, "Summer", ["Calvin Harris", "Someone Else"], "Original Mix")
        assert _validate_match(scraped, bp) is True

    def test_accent_normalization_in_validation(self):
        scraped = ScrapedTrack(1, "Röyksopp", "What Else Is There")
        bp = BeatportTrack(789, "What Else Is There", ["Royksopp"], "Original Mix")
        assert _validate_match(scraped, bp) is True

    def test_short_artist_name(self):
        scraped = ScrapedTrack(1, "DJ", "Track")
        bp = BeatportTrack(100, "Track", ["DJ Shadow"], "Original Mix")
        assert _validate_match(scraped, bp) is True
