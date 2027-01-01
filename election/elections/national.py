"""
What voters are offered: the national parties, plus "Other" for every other party.

National parties are those that passed the 3% threshold in the House of Representatives
election of 5 March 2026. Suman chose these, and then "Other", on 2 January 2027.
They are never ranked in the app: voters see them alphabetically, with "Other" last.
"""
# Election Commission registration numbers (party/data/ecn_parties_2083-01-30.csv).
NATIONAL_PARTIES = {
    '187': 'Rastriya Swatantra Party',
    '38': 'Nepali Congress',
    '32': 'CPN (Unified Marxist-Leninist)',
    '207': 'Nepali Communist Party',
    '204': 'Shram Sanskriti Party',
    '16': 'Rastriya Prajatantra Party',
}

# "Other" is a row in the party table with no registration number, so votes for it are
# saved, changed and counted like any other.
OTHER_NAME = 'Other'
OTHER_NAME_NE = 'अन्य (Other)'


def is_other(party):
    return party.name == OTHER_NAME and party.ecn_registration_number is None


def name_order(party):
    """Sort key: alphabetical, with "Other" last."""
    return is_other(party), party.name


def parties_on_offer(election):
    """(parties, other): the active parties alphabetically, and the "Other" choice (None when it isn't offered)."""
    standing = sorted(election.parties.active(), key=name_order) if election else []
    parties = [party for party in standing if not is_other(party)]
    return parties, next((party for party in standing if is_other(party)), None)


def is_national_list(parties):
    """True when these are exactly the national parties, so the page can say so."""
    return {party.ecn_registration_number for party in parties} == set(NATIONAL_PARTIES)
