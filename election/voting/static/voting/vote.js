// One tap, one vote: a second tap on the button while the first is being sent does nothing.
(function () {
    var form = document.getElementById('voteForm');
    if (!form) { return; }
    var sending = false;
    form.addEventListener('submit', function (event) {
        if (sending) { event.preventDefault(); return; }
        sending = true;
        form.querySelector('button[type=submit]').textContent = 'Sending your vote…';
    });
    window.addEventListener('pageshow', function (event) {
        if (event.persisted) { location.reload(); }  // came Back: show the vote as it is now
    });
})();

// Vote page, first vote: "Are you 18 or over?" comes first; the rest shows after a yes.
// (Without this script everything shows, and the server still checks the answer.)
(function () {
    var rest = document.getElementById('afterAge');
    if (!rest) { return; }  // returning voter
    function update() {
        rest.hidden = !document.getElementById('adult_yes').checked;
        document.getElementById('underAge').hidden = !document.getElementById('adult_no').checked;
    }
    document.getElementById('ageStep').addEventListener('change', update);
    window.addEventListener('pageshow', update);  // also after the Back button
    update();
})();

// Vote page: Province -> District -> Local unit dropdowns (from the place list sent with
// the page) and a search box that filters the party list.
(function () {
    var dataEl = document.getElementById('ddPlaces');
    var province = document.getElementById('province');
    var district = document.getElementById('district');
    var unit = document.getElementById('id_municipality');
    if (!dataEl || !province) { return; }  // returning voter: home area already saved
    var places = JSON.parse(dataEl.textContent);

    function fill(select, items, placeholder) {
        select.innerHTML = '';
        var first = document.createElement('option');
        first.value = '';
        first.textContent = placeholder;
        select.appendChild(first);
        items.forEach(function (item) {
            var option = document.createElement('option');
            option.value = item.id;
            option.textContent = item.name;
            select.appendChild(option);
        });
        select.disabled = items.length === 0;
    }

    function onProvince() {
        var id = Number(province.value);
        fill(district, places.districts.filter(function (d) { return d.province_id === id; }),
             id ? 'Choose a district' : 'Choose a province first');
        fill(unit, [], 'Choose a district first');
    }

    function onDistrict() {
        var id = Number(district.value);
        fill(unit, places.municipalities.filter(function (m) { return m.district_id === id; }),
             id ? 'Choose your local unit' : 'Choose a district first');
    }

    fill(province, places.provinces, 'Choose a province');
    province.addEventListener('change', onProvince);
    district.addEventListener('change', onDistrict);

    // After a form error, put back the local unit the person had chosen.
    var selected = Number(unit.dataset.selected);
    if (selected) {
        var m = places.municipalities.find(function (x) { return x.id === selected; });
        var d = m && places.districts.find(function (x) { return x.id === m.district_id; });
        if (d) {
            province.value = d.province_id; onProvince();
            district.value = d.id; onDistrict();
            unit.value = m.id;
        }
    }

})();

(function () {
    // Party search: matches English or Nepali name, symbol or abbreviation. Runs for first
    // votes and for returning voters (who don't get the place list).
    var search = document.getElementById('partySearch');
    var parties = Array.prototype.slice.call(document.querySelectorAll('.dd-party'));
    var none = document.getElementById('partyNone');
    if (search) {
        search.addEventListener('input', function () {
            var q = search.value.trim().toLowerCase();
            var shown = 0;
            parties.forEach(function (p) {
                var match = !q || p.dataset.search.indexOf(q) !== -1 || p.querySelector('input').checked;
                p.classList.toggle('d-none', !match);
                if (match) { shown += 1; }
            });
            none.classList.toggle('d-none', shown > 0);
        });
    }
})();
