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

// First vote: one question at a time (age, province, district, local unit, party). Choosing an
// answer opens the next question; Back, on the page or the phone, returns to the one before.
(function () {
    var dataEl = document.getElementById('ddPlaces');
    if (!dataEl) { return; }  // returning voter: only the party list
    var places = JSON.parse(dataEl.textContent);
    var steps = Array.prototype.slice.call(document.querySelectorAll('[data-step]'));
    var unit = document.getElementById('id_municipality');
    var PARTY = steps.length - 1;
    var province = null, district = null;

    function el(id) { return document.getElementById(id); }
    function byId(list, id) { return list.find(function (item) { return item.id === id; }); }

    function show(step) {
        steps.forEach(function (node, i) { node.hidden = i !== step; });
        el('stepCount').textContent = 'Step ' + (step + 1) + ' of ' + steps.length;
        el('stepBack').hidden = step === 0;
    }
    function next(step) {
        history.pushState({ step: step }, '');
        show(step);
        window.scrollTo(0, 0);
        steps[step].querySelector('legend').focus({ preventScroll: true });  // screen readers read the new question
    }
    window.addEventListener('popstate', function (event) { show(event.state && event.state.step || 0); });
    el('stepBack').addEventListener('click', function () { history.back(); });

    function choices(box, items, chosen, onChoose) {
        el(box).replaceChildren.apply(el(box), items.map(function (item) {
            var button = document.createElement('button');
            button.type = 'button';
            button.className = 'dd-choice';
            button.textContent = item.name;
            button.setAttribute('aria-pressed', item === chosen);
            button.addEventListener('click', function () { onChoose(item); });
            return button;
        }));
    }
    function draw() {
        choices('provinces', places.provinces, province, function (item) {
            if (item !== province) { province = item; district = null; unit.value = ''; }
            draw(); next(2);
        });
        choices('districts', places.districts.filter(function (d) { return province && d.province_id === province.id; }), district, function (item) {
            if (item !== district) { district = item; unit.value = ''; }
            draw(); next(3);
        });
        var chosen = byId(places.municipalities, Number(unit.value));
        choices('units', places.municipalities.filter(function (m) { return district && m.district_id === district.id; }), chosen, function (item) {
            unit.value = item.id;
            draw(); next(PARTY);
        });
        el('inProvince').textContent = province ? 'In ' + province.name : '';
        el('inDistrict').textContent = district ? 'In ' + district.name + ' district, ' + province.name : '';
        el('homeArea').textContent = chosen ? 'Your home area: ' + chosen.name + ', ' + district.name : '';
    }

    function underAge() { el('underAge').hidden = !el('adult_no').checked; }
    el('adult_no').addEventListener('click', underAge);
    el('adult_yes').addEventListener('click', function () { underAge(); next(1); });

    // After a form error, put back what they chose and open the question with the problem.
    var unitBefore = byId(places.municipalities, Number(unit.value));
    if (unitBefore) {
        district = byId(places.districts, unitBefore.district_id);
        province = byId(places.provinces, district.province_id);
    } else {
        unit.value = '';
    }
    draw();
    history.replaceState({ step: 0 }, '');
    show(0);
    underAge();
    if (steps[0].dataset.sent && el('adult_yes').checked) {
        for (var step = 1; step <= (unitBefore ? PARTY : 1); step += 1) { history.pushState({ step: step }, ''); }
        show(step - 1);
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
