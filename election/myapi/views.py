from django.shortcuts import render
from rest_framework import viewsets

from myapi.serializers import ProvinceSerializer, DistrictSerializer, MunicipalityListSerializer, MunicipalitySerializer
from address.models import District, Province,Municipality

# Read-only: the public can list and view addresses, but only the admin can change them.

class ProvinceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Province.objects.all().order_by('name')
    serializer_class = ProvinceSerializer

class DistrictViewSet(viewsets.ReadOnlyModelViewSet):
    """Filter with ?province=<id> for the address picker."""
    queryset = District.objects.all().order_by('name')
    serializer_class = DistrictSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        province = self.request.query_params.get('province')
        if province is not None:
            queryset = queryset.filter(province_id=province) if province.isdigit() else queryset.none()
        return queryset

class MunicipalityViewSet(viewsets.ReadOnlyModelViewSet):
    """Filter with ?district=<id> for the address picker. The full list leaves out the boundaries
    (they are large); one district's list and a single local unit include them."""
    queryset = Municipality.objects.all().order_by('name')
    serializer_class = MunicipalitySerializer

    def is_full_list(self):
        return self.action == 'list' and 'district' not in self.request.query_params

    def get_serializer_class(self):
        return MunicipalityListSerializer if self.is_full_list() else MunicipalitySerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.is_full_list():
            return queryset.defer('coordinate')
        district = self.request.query_params.get('district')
        if district is not None:
            queryset = queryset.filter(district_id=district) if district.isdigit() else queryset.none()
        return queryset
