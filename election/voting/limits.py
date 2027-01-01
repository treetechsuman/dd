"""
Spam limit: how many votes one internet address can send in an hour.

It slows down a program sending fake votes; it is not proof against fraud. The numbers are
generous because a family, a school or a whole mobile network in Nepal can share one address.

Privacy: the address is never saved or logged here. Only a scrambled code made from it is
kept, in memory, for up to an hour. Counts start again when the site restarts. They are held
per process, so the limit relies on the server running one worker (deploy/start.sh).
"""
import ipaddress

from django.conf import settings
from django.core.cache import cache
from django.utils.crypto import salted_hmac

HOUR = 60 * 60

NEW_VOTE = 'new'        # a browser's first vote
CHANGE_VOTE = 'change'  # a returning browser changing its vote


def client_address(request):
    """The visitor's address. On the server it comes from the header Cloudflare sets."""
    address = ''
    if settings.CLIENT_IP_HEADER:
        address = request.META.get(settings.CLIENT_IP_HEADER, '')
    try:
        ip = ipaddress.ip_address((address or request.META.get('REMOTE_ADDR', '')).strip())
    except ValueError:
        return 'unknown'
    if ip.version == 6:
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        # One home or phone holds a whole /64 block, so count the block, not each address in it.
        return str(ipaddress.ip_network((ip, 64), strict=False))
    return str(ip)


def allow_vote(request, kind):
    """Count one vote from this visitor's address; False when it is over the hourly limit."""
    limit = {NEW_VOTE: settings.VOTE_LIMIT_NEW_PER_HOUR, CHANGE_VOTE: settings.VOTE_LIMIT_CHANGES_PER_HOUR}[kind]
    code = salted_hmac('voting.limits', client_address(request), algorithm='sha256').hexdigest()
    key = f'votes:{kind}:{code}'
    cache.add(key, 0, HOUR)
    try:
        return cache.incr(key) <= limit
    except ValueError:  # the hour ended between the two lines
        cache.set(key, 1, HOUR)
        return True
