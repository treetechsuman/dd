// Full-screen map of Nepal: provinces, districts and local units. Hover (with a mouse) or tap
// an area to show it on the information board. Hovering is a preview; a click or tap stays.
// On a phone, areas are too small to tap with the whole country showing, so taps step in:
// province, then district, then local unit, zooming each time.
(function () {
    // The official map's province colours.
    var PROVINCE_COLOURS = {
        'Koshi Province': '#b5ecf6', 'Madhesh Province': '#f8c3da', 'Bagmati Province': '#f8cdaa',
        'Gandaki Province': '#f6f1b5', 'Lumbini Province': '#b7c6f3', 'Karnali Province': '#ddc0f6',
        'Sudur-Paschim Province': '#c4f2bb'
    };
    var LEVELS = { provinces: 'Province', districts: 'District', municipalities: 'Local unit' };
    var NEPAL = [[26.34, 80.05], [30.48, 88.21]];

    var areas = {};         // 'districts/12' -> { key, level, name, parent, shape }
    var selected = null;    // clicked or tapped: stays on the board
    var shown = null;       // on the board now (the selected area, or a hover preview)
    var waiting = null;     // picked from the list before its shape had loaded
    var highlight = null;

    function el(id) { return document.getElementById(id); }
    function onPhone() { return window.matchMedia('(max-width: 767.98px)').matches; }
    function canHover() { return window.matchMedia('(hover: hover)').matches; }
    function stepsIn() { return onPhone() || !canHover(); }

    // Canvas keeps 837 shapes smooth on a phone.
    var map = L.map('adMap', { preferCanvas: true, zoomSnap: 0.25 });
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 16, attribution: '&copy; <a href="https://www.esri.com">Esri</a>'
    }).addTo(map);
    // Lines drawn above the areas; they never catch the mouse.
    [['adLines', 450], ['adHighlight', 460]].forEach(function (pane) {
        map.createPane(pane[0]).style.zIndex = pane[1];
        map.getPane(pane[0]).style.pointerEvents = 'none';
    });

    // Zoom to an area, keeping it clear of the board. It is fitted again when the screen changes
    // (a phone is turned), until the person moves the map themselves.
    var fitted = null;
    function zoomTo(bounds, options) {
        fitted = bounds;
        map.fitBounds(bounds, Object.assign(onPhone()
            ? { paddingTopLeft: [10, 70], paddingBottomRight: [10, el('adBoard').offsetHeight + 10] }
            : { paddingTopLeft: [10, 70], paddingBottomRight: [el('adBoard').offsetWidth + 30, 20] }, options));
    }
    ['pointerdown', 'wheel', 'keydown'].forEach(function (type) {
        el('adMap').addEventListener(type, function () { fitted = null; }, { capture: true, passive: true });
    });

    // ---- Information board ----
    function show(area) {
        if (area === shown) { return; }
        shown = area;
        allParties = false;
        showVotes();
        if (highlight) { highlight.remove(); highlight = null; }
        el('adBoardEmpty').hidden = !!area;
        el('adBoardArea').hidden = !area;
        if (!area) { return; }

        highlight = L.polygon(area.shape.getLatLngs(), {
            pane: 'adHighlight', interactive: false, color: '#14213d', weight: 3, fillColor: '#1f4e8c', fillOpacity: 0.25
        }).addTo(map);
        el('adLevel').textContent = LEVELS[area.level];
        el('adName').textContent = area.name;
        var crumbs = [];
        for (var parent = areas[area.parent]; parent; parent = areas[parent.parent]) { crumbs.unshift(parent); }
        el('adCrumbs').replaceChildren.apply(el('adCrumbs'), crumbs.map(function (parent) {
            var button = document.createElement('button');
            button.type = 'button';
            button.textContent = parent.name + (parent.level === 'districts' ? ' district' : '');
            button.addEventListener('click', function () { select(parent); zoomTo(parent.shape.getBounds()); });
            return button;
        }));
    }

    function select(area) {
        var thanks = document.querySelector('.ad-thanks');
        if (area && thanks) { thanks.remove(); }  // read by now, and it would sit under the close button
        selected = area;
        show(area);
    }

    // ---- Live votes for the area on the board (or the whole country) ----
    var SHORT_LIST = 5;
    var results = null;        // the last answer from /api/results/
    var allParties = false;    // "Show all parties" pressed for this area

    function add(parent, tag, text, className) {
        var node = document.createElement(tag);
        if (text) { node.textContent = text; }
        if (className) { node.className = className; }
        parent.appendChild(node);
        return node;
    }

    function showVotes() {
        if (!results) { return; }
        var box = document.createDocumentFragment();
        var area = (results.areas || {})[shown ? shown.key : 'nepal'];
        if (results.vote_first) {
            add(box, 'p', 'Vote first to see the results.', 'mb-0');
        } else if (!results.results_public) {
            add(box, 'p', 'Results are not being shown at the moment.', 'mb-0');
        } else if (!area) {
            add(box, 'p', results.voting_open ? 'No votes here yet.' : 'No votes yet. Voting is not open.', 'mb-0');
        } else {
            var total = add(box, 'p', '', 'ad-votes-total');
            add(total, 'b', area.votes.toLocaleString('en-AU'));
            total.append(shown ? (area.votes === 1 ? ' person has voted' : ' people have voted')
                : (area.votes === 1 ? ' vote cast in this app' : ' votes cast in this app'));
            if (area.parties) {
                var list = add(box, 'ul', '', 'ad-results');
                area.parties.slice(0, allParties ? undefined : SHORT_LIST).forEach(function (row) {
                    var party = results.parties[row[0]], percent = 100 * row[1] / area.votes;
                    var item = add(list, 'li');
                    var picture = add(item, party.symbol ? 'img' : 'span');
                    if (party.symbol) { picture.src = party.symbol; picture.alt = ''; }
                    add(item, 'span', party.name);
                    add(item, 'span', row[1].toLocaleString('en-AU') + ' (' + Math.round(percent) + '%)', 'ad-count');
                    add(add(item, 'span', '', 'ad-bar'), 'i').style.width = percent + '%';
                });
                if (area.parties.length > SHORT_LIST && !allParties) {
                    var more = add(box, 'button', 'Show all ' + area.parties.length + ' parties', 'ad-more');
                    more.type = 'button';
                    more.addEventListener('click', function () { allParties = true; showVotes(); });
                }
            } else {
                add(box, 'p', 'The result by party shows from ' + results.min_votes + ' votes.', 'mb-0');
            }
            add(box, 'p', 'Not official. An unverified test, updated live.', 'ad-votes-note');
        }
        el('adVotes').replaceChildren(box);
    }

    function refreshVotes() {
        if (document.hidden) { return; }
        getJson('/api/results/').then(function (answer) {
            var first = !results;
            results = answer;
            showVotes();
            if (first && fitted) { zoomTo(fitted, { animate: false }); }  // the board may have grown over the map
        }).catch(function () {
            if (!results) { el('adVotes').textContent = 'The votes could not load. Trying again soon.'; }
        });
    }

    // The area a click or tap means: on a phone, the next level down from what is already open.
    function pick(unit) {
        if (!stepsIn()) { select(unit); return; }
        var path = [];
        for (var area = unit; area; area = areas[area.parent]) { path.unshift(area); }
        var open = path.indexOf(selected);
        if (open === -1 && selected) { open = path.indexOf(areas[selected.parent]); }  // a neighbour: same level
        var next = path[Math.min(open + 1, path.length - 1)];
        select(next);
        zoomTo(next.shape.getBounds());
    }

    // Local unit borders are only clutter on a phone until it is zoomed in.
    function unitLines() { return !onPhone() || map.getZoom() >= 7; }
    var unitLinesOn = null;
    map.on('zoomend', function () {
        if (unitLinesOn === unitLines()) { return; }
        unitLinesOn = unitLines();
        Object.keys(areas).forEach(function (key) {
            if (areas[key].level === 'municipalities') { areas[key].shape.setStyle({ stroke: unitLinesOn }); }
        });
    });

    // ---- Drawing ----
    function toLatLngs(text) {  // "lng,lat lng,lat ..." as stored in the database
        return text.trim().split(/\s+/).map(function (pair) {
            var p = pair.split(',');
            return [parseFloat(p[1]), parseFloat(p[0])];
        });
    }

    function keyOf(url) { return url.match(/(\w+\/\d+)\/$/)[1]; }

    function draw(item, parentUrl, style) {
        if (!item.coordinate) { return; }
        var key = keyOf(item.url);
        var area = { key: key, level: key.split('/')[0], name: item.name, parent: parentUrl && keyOf(parentUrl) };
        area.shape = L.polygon(toLatLngs(item.coordinate), style).addTo(map);
        area.shape.on('click', function () { pick(area); });
        if (canHover() && !onPhone()) {
            area.shape.on('mouseover', function () { show(area); });
            area.shape.on('mouseout', function () { show(selected); });
        }
        areas[key] = area;
        if (waiting === key) { waiting = null; select(area); zoomTo(area.shape.getBounds()); }
        return area;
    }

    function addLine(area, style) {
        L.polygon(area.shape.getLatLngs(), Object.assign({ pane: 'adLines', interactive: false, fill: false }, style)).addTo(map);
    }

    // ---- Loading: provinces, then districts, then local units one district at a time ----
    function getJson(url, lastTry) {
        var stop = new AbortController();
        var timer = setTimeout(function () { stop.abort(); }, 20000);
        return fetch(url, { signal: stop.signal }).then(function (response) {
            if (!response.ok) { throw new Error(response.status); }
            return response.json();
        }).finally(function () { clearTimeout(timer); }).catch(function (error) {
            if (lastTry) { throw error; }
            return getJson(url, true);
        });
    }

    async function load() {
        (await getJson('/api/provinces/')).forEach(function (province) {
            var area = draw(province, null, {
                stroke: false, fillColor: PROVINCE_COLOURS[province.name] || '#e3e7ec', fillOpacity: 0.85
            });
            if (area) { addLine(area, { color: '#222', weight: 1.8 }); }
        });
        el('adStatus').textContent = 'Loading districts…';
        var districts = await getJson('/api/districts/');
        districts.forEach(function (district) {
            var area = draw(district, district.province, { stroke: false, fillOpacity: 0 });
            if (area) { addLine(area, { color: '#444', weight: 1, dashArray: '4 3' }); }
        });

        el('adStatus').textContent = 'Loading local units…';
        var queue = districts.map(function (district) { return keyOf(district.url).split('/')[1]; });
        var failed = 0;
        async function worker() {
            while (queue.length) {
                try {
                    (await getJson('/api/municipalities/?district=' + queue.shift())).forEach(function (unit) {
                        draw(unit, unit.district, { stroke: unitLines(), color: '#555', weight: 0.4, fillOpacity: 0 });
                    });
                } catch (error) { failed += 1; }
            }
        }
        await Promise.all([worker(), worker(), worker(), worker()]);
        el('adStatus').textContent = failed ? 'Some local units could not load. Refresh the page to try again.' : '';
    }

    // ---- Buttons and the area list ----
    el('adWhole').addEventListener('click', function () { select(null); zoomTo(NEPAL); });
    el('adBoardClose').addEventListener('click', function () { select(null); });

    function open(key) {
        var area = areas[key];
        if (area) { select(area); zoomTo(area.shape.getBounds()); } else { waiting = key; }
    }
    el('adTree').addEventListener('click', function (event) {
        var pick = event.target.closest('.ad-pick');
        if (!pick) { return; }
        bootstrap.Offcanvas.getOrCreateInstance(el('adFinder')).hide();
        open(pick.dataset.area);
    });
    if (el('adMine')) { el('adMine').addEventListener('click', function () { open(this.dataset.area); }); }  // just voted

    el('adSearch').addEventListener('input', function () {
        var words = this.value.trim().toLowerCase();
        // A group stays when its own name matches (with everything in it) or something inside does.
        function filter(item, parentMatches) {
            var group = item.querySelector(':scope > details');
            var name = (group ? group.querySelector('summary') : item).textContent.toLowerCase();
            var matches = parentMatches || name.includes(words);
            var inside = false;
            if (group) {
                group.querySelectorAll(':scope > ul > li').forEach(function (child) { inside = filter(child, matches) || inside; });
                group.open = !!words && inside && !matches;
            }
            item.hidden = !(matches || inside);
            return !item.hidden;
        }
        var any = false;
        el('adTree').querySelectorAll(':scope > li').forEach(function (item) { any = filter(item, false) || any; });
        el('adNoMatch').hidden = any;
    });

    new ResizeObserver(function () {
        map.invalidateSize({ animate: false });
        if (fitted) { zoomTo(fitted, { animate: false }); }
    }).observe(el('adMap'));
    zoomTo(NEPAL);
    // /address/#municipalities/12 opens the map on that area.
    if (/^#(provinces|districts|municipalities)\/\d+$/.test(location.hash)) { waiting = location.hash.slice(1); }
    refreshVotes();
    setInterval(refreshVotes, 15000);
    document.addEventListener('visibilitychange', refreshVotes);
    load().catch(function () { el('adStatus').textContent = 'The map could not load. Please refresh the page.'; });
})();
