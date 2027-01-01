"""
The national parties: those that passed the 3% threshold in the House of Representatives
election of 5 March 2026. Suman chose on 2 January 2027 to offer only these to voters.
They are never ranked in the app: voters always see them alphabetically.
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


def is_national_list(parties):
    """True when these are exactly the national parties, so the page can say so."""
    return {party.ecn_registration_number for party in parties} == set(NATIONAL_PARTIES)
