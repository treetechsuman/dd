function myMap() {
    // Initialize the map centered on Nepal
    var map = L.map('googleMap').setView([28.3949, 84.1240], 7);

    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 18,
        attribution: '&copy; <a href="https://www.esri.com">Esri</a> &mdash; Esri, DeLorme, NAVTEQ'
    }).addTo(map);

    //get data of province from backend
    $.get("http://127.0.0.1:8000/api/provinces/", function(provinces, status){
        //loop through province data
        $.each(provinces, function(key, province) {
            var provinceLabel = province.name;

            //if province coordinate is not empty
            if(province.coordinate!=""){
                var provinceCoordinate = buildLatLngArrayFromString(province.coordinate);
                var provincePolygon = L.polygon(provinceCoordinate, {
                    color: '#1100fc',
                    weight: 2,
                    opacity: 0.9,
                    fillColor: getRandomColor(),
                    fillOpacity: 0.7
                });
                attachPolygonInfoWindow(provincePolygon,provinceLabel)
                provincePolygon.addTo(map);
            }

            //loop through districts data
            $.each(province.districts,function(key,districtUrl){
                //get request for individual district
                $.get(districtUrl,function(district,status){
                    var districtLabel = provinceLabel + " > " + district.name;

                    //district level
                    // if district coordinate is not empty
                    if(district.coordinate!=""){
                        //convert string to coordinates array
                        var districCoordinate = buildLatLngArrayFromString(district.coordinate);
                        // Construct the polygon.
                        var districPolygon = L.polygon(districCoordinate, {
                            color: '#fc1100',
                            weight: 1,
                            opacity: 0.9,
                            fillColor: getRandomColor(),
                            fillOpacity: 0.35
                        });
                        attachPolygonInfoWindow(districPolygon,districtLabel)
                        //draw polygon on map
                        districPolygon.addTo(map);
                    }

                    //loop through Municipaliteis data
                    $.each(district.municipalities,function(key,municipalityUrl){
                        //get request for individual municipality
                        $.get(municipalityUrl,function(municipality,status){
                            if(municipality.coordinate!=""){
                                //convert string to coordinates array
                                var municipalityCoordinate = buildLatLngArrayFromString(municipality.coordinate);
                                var municipalityLabel = districtLabel + " > " + municipality.name;

                                // Construct the polygon.
                                var municipalityPolygon = L.polygon(municipalityCoordinate, {
                                    color: '#000000',
                                    weight: 0,
                                    opacity: 0.6,
                                    fillColor: getRandomColor(),
                                    fillOpacity: 0.15
                                });
                                attachPolygonInfoWindow(municipalityPolygon,municipalityLabel)
                                municipalityPolygon.addTo(map);
                            }
                        });
                    });
                });
            });
        });//end of each loop
    });//end of get province


    }//end mymap function
