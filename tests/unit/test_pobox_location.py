"""
Tests for PO Box-only unit addresses (issue #4).

Valid inputs: Post 4879 Groton card from reference HTML with its unit-address
              replaced by test addresses
Expected outputs: PO Box-only address becomes the meeting location and is tagged
                  QUALITY_POBOX_LOCATION instead of REQUIRED_MISSING_LOCATION
"""
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from src.pipeline.core.quality_scorer import UnitQualityScorer
from src.pipeline.processing.html_extractor import extract_unit_fields

REFERENCE_HTML = (Path(__file__).parent.parent / 'reference' / 'units' / 'scraped'
                  / 'joinexploring_01450.html')


def extract_post_4879(address_html):
    """Extract Post 4879 Groton with its unit-address replaced by address_html."""
    soup = BeautifulSoup(REFERENCE_HTML.read_text(encoding='utf-8'), 'html.parser')
    wrapper = soup.find_all('div', class_='card-body')[0]
    unit_name = soup.find_all('div', class_='unit-name')[0]
    address_div = wrapper.find('div', class_='unit-address')
    address_div.clear()
    address_div.append(BeautifulSoup(address_html, 'html.parser'))
    unit = extract_unit_fields(wrapper, 0, unit_name)
    assert unit['primary_identifier'].startswith('Post 4879')
    return unit


@pytest.mark.unit
@pytest.mark.parametrize('address_html', [
    'PO Box 314 <br>Groton MA 01450',
    'P.O. Box 314<br>Groton MA 01450',
    'Post Office Box 314<br>Groton MA 01450',
])
def test_pobox_only_address_gets_pobox_tag(address_html):
    """
    Valid inputs: PO Box-only unit-address with town, state and zip
    Expected outputs: meeting location kept, QUALITY_POBOX_LOCATION tag,
                      no REQUIRED_MISSING_LOCATION tag
    """
    unit = extract_post_4879(address_html)

    assert 'Box 314' in unit['meeting_location']
    assert unit['meeting_location_source'] == 'address_pobox'
    assert 'QUALITY_POBOX_LOCATION' in unit['quality_tags']
    assert 'REQUIRED_MISSING_LOCATION' not in unit['quality_tags']


@pytest.mark.unit
def test_pobox_only_address_gets_half_location_credit():
    """
    Valid inputs: PO Box-only unit-address
    Expected outputs: score is half a location weight above the same unit with no address
    """
    with_pobox = extract_post_4879('PO Box 314 <br>Groton MA 01450')
    without_address = extract_post_4879('')
    scorer = UnitQualityScorer()
    weights = (scorer.weights.SPECIALIZED_REQUIRED if scorer.is_specialized_unit(with_pobox)
               else scorer.weights.STANDARD_REQUIRED)

    assert 'REQUIRED_MISSING_LOCATION' in without_address['quality_tags']
    assert with_pobox['completeness_score'] == pytest.approx(
        without_address['completeness_score'] + weights['meeting_location'] * 0.5, abs=0.1)


@pytest.mark.unit
def test_street_address_with_pobox_is_not_pobox_location():
    """
    Valid inputs: unit-address with both a street address and a PO Box
    Expected outputs: street address used, no QUALITY_POBOX_LOCATION tag
    """
    unit = extract_post_4879('22 Church Street PO Box 898<br>Groton MA 01450')

    assert unit['meeting_location_source'] == 'address'
    assert 'QUALITY_POBOX_LOCATION' not in unit['quality_tags']
    assert 'REQUIRED_MISSING_LOCATION' not in unit['quality_tags']
