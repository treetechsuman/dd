from django.db.models import Prefetch
from django.shortcuts import render

from address.models import District, Province, Municipality

# Create your views here.
def index(request):
    # The side list only needs names: leave out the boundaries (the map loads them from the
    # API) and fetch each level in one query.
    municipalities = Municipality.objects.defer('coordinate')
    districts = District.objects.defer('coordinate').prefetch_related(
        Prefetch('municipalities', queryset=municipalities))
    provinces = Province.objects.defer('coordinate').prefetch_related(
        Prefetch('districts', queryset=districts))
    context = {'provinces': provinces}
    return render(request,'address/index.html',context)