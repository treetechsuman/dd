function myMap() {
    // Initialize the map centered on Nepal
    var map = L.map('googleMap').setView([28.3949, 84.1240], 7);

    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 18,
        attribution: '&copy; <a href="https://www.esri.com">Esri</a> &mdash; Esri, DeLorme, NAVTEQ'
    }).addTo(map);

    // Draw one area, labelled with its full path (Province > District > Local unit).
    function drawArea(area, label, style) {
        if (area.coordinate == "") { return; }
        style.fillColor = getRandomColor();
        var polygon = L.polygon(buildLatLngArrayFromString(area.coordinate), style);
        attachPolygonInfoWindow(polygon, label);
        polygon.addTo(map);
    }

    // Each level is drawn on top of the one before. Local units come one district at a time:
    // 79 requests in all, where asking for every area by itself took 838.
    $.get("/api/provinces/", function(provinces) {
        var provinceNames = {};
        $.each(provinces, function(key, province) {
            provinceNames[province.url] = province.name;
            drawArea(province, province.name, {color: '#1100fc', weight: 2, opacity: 0.9, fillOpacity: 0.7});
        });

        $.get("/api/districts/", function(districts) {
            var labels = {};
            $.each(districts, function(key, district) {
                labels[district.url] = provinceNames[district.province] + " > " + district.name;
                drawArea(district, labels[district.url], {color: '#fc1100', weight: 1, opacity: 0.9, fillOpacity: 0.35});
            });

            $.each(districts, function(key, district) {
                var districtId = district.url.match(/(\d+)\/$/)[1];
                $.get("/api/municipalities/", {district: districtId}, function(municipalities) {
                    $.each(municipalities, function(key, municipality) {
                        drawArea(municipality, labels[district.url] + " > " + municipality.name,
                            {color: '#000000', weight: 0, opacity: 0.6, fillOpacity: 0.15});
                    });
                });
            });
        });
    });
}
