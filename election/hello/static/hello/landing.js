// Landing page map, styled after the Survey Department's official administrative map of
// Nepal: each province in its own pale colour with a dark border, thin dashed district
// lines, on a plain grey base map. These are province colours, not party colours; results
// will replace them once voting opens. Tap or hover a province to show its name in the
// information panel.
(function () {
    var mapEl = document.getElementById('ddMap');
    if (!mapEl || typeof L === 'undefined') { return; }

    // Colours picked to match the official map's legend.
    var PROVINCE_COLOURS = {
        'Koshi Province': '#b5ecf6',
        'Madhesh Province': '#f8c3da',
        'Bagmati Province': '#f8cdaa',
        'Gandaki Province': '#f6f1b5',
        'Lumbini Province': '#b7c6f3',
        'Karnali Province': '#ddc0f6',
        'Sudur-Paschim Province': '#c4f2bb'
    };
    var FALLBACK_COLOUR = '#e3e7ec';
    var OUTLINE = { color: '#222', weight: 1.6 };
    var OUTLINE_ACTIVE = { color: '#000', weight: 3.5 };

    // zoomSnap 0.25 lets Nepal (wide and short) fill a narrow phone screen instead of
    // rounding down to a whole zoom step.
    var map = L.map(mapEl, { scrollWheelZoom: false, zoomSnap: 0.25 }).setView([28.3949, 84.1240], 6);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 16,
        attribution: '&copy; <a href="https://www.esri.com">Esri</a>'
    }).addTo(map);

    // Drawing order, bottom to top: province colours (tappable), dashed district lines,
    // then province borders, so district lines never cover a province border.
    map.createPane('ddDistricts').style.zIndex = 450;
    map.createPane('ddOutlines').style.zIndex = 460;
    map.getPane('ddDistricts').style.pointerEvents = 'none';
    map.getPane('ddOutlines').style.pointerEvents = 'none';

    var nameEl = document.getElementById('ddPlaceName');
    var hintEl = document.getElementById('ddPlaceHint');
    var activeOutline = null;

    // "lng,lat lng,lat ..." (as stored in the database) -> [[lat, lng], ...] for Leaflet.
    function toLatLngs(text) {
        return text.trim().split(/\s+/).map(function (pair) {
            var p = pair.split(',');
            return [parseFloat(p[1]), parseFloat(p[0])];
        });
    }

    function select(outline, name) {
        if (activeOutline) { activeOutline.setStyle(OUTLINE); }
        activeOutline = outline;
        outline.setStyle(OUTLINE_ACTIVE);
        nameEl.textContent = name;
        hintEl.textContent = 'Province. Results by local unit will show here.';
    }

    function drawDistricts() {
        return fetch('/api/districts/')
            .then(function (response) { return response.json(); })
            .then(function (districts) {
                districts.forEach(function (district) {
                    if (!district.coordinate) { return; }
                    L.polygon(toLatLngs(district.coordinate), {
                        pane: 'ddDistricts', interactive: false, fill: false,
                        color: '#444', weight: 0.8, opacity: 0.8, dashArray: '3 3'
                    }).addTo(map);
                });
            });
    }

    fetch('/api/provinces/')
        .then(function (response) { return response.json(); })
        .then(function (provinces) {
            var group = L.featureGroup();
            provinces.forEach(function (province) {
                if (!province.coordinate) { return; }
                var latLngs = toLatLngs(province.coordinate);
                var fill = L.polygon(latLngs, {
                    stroke: false, fillColor: PROVINCE_COLOURS[province.name] || FALLBACK_COLOUR, fillOpacity: 0.9
                });
                var outline = L.polygon(latLngs, Object.assign({ pane: 'ddOutlines', interactive: false, fill: false }, OUTLINE));
                var label = province.name.replace(' Province', '').replace('Sudur-Paschim', 'Sudurpaschim');
                fill.bindTooltip(label, { permanent: true, direction: 'center', className: 'dd-province-label' });
                fill.on('mouseover click', function () { select(outline, province.name); });
                fill.addTo(group);
                outline.addTo(map);
            });
            group.addTo(map);
            map.fitBounds(group.getBounds(), { padding: [10, 10] });
            return drawDistricts();  // after the provinces, so the map shows sooner
        })
        .catch(function () {
            hintEl.textContent = 'The map could not load. Please refresh the page.';
        });
})();
