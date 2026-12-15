function processPrompt() {
    const promptText = document.getElementById('promptInput').value.trim();
    if (!promptText) return;

    document.getElementById('submitBtn').disabled = true;
    document.getElementById('loader').classList.remove('hidden');
    document.getElementById('tableWrapper').classList.add('hidden');

    fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: promptText })
    })
    .then(res => res.json())
    .then(data => {
        document.getElementById('submitBtn').disabled = false;
        document.getElementById('loader').classList.add('hidden');
        document.getElementById('tableWrapper').classList.remove('hidden');

        if (data.status === 'success') {
            document.getElementById('mProfile').innerText = data.metrics.profile;
            document.getElementById('mTokens').innerText = data.metrics.max_predict_tokens;
            document.getElementById('mStrategy').innerText = data.metrics.routing_strategy;
            document.getElementById('mLatency').innerText = data.metrics.execution_time_sec.toFixed(4) + 's';

            const cachePill = document.getElementById('mCache');
            cachePill.innerText = data.metrics.cache;
            cachePill.className = 'metric-value ' + (data.metrics.cache === 'HIT' ? 'status-HIT' : 'status-MISS');

            document.getElementById('sqlOutput').innerText = data.sql;
            renderTable(data.data);
        } else {
            document.getElementById('mProfile').innerText = 'ERROR';
            document.getElementById('mTokens').innerText = '0';
            document.getElementById('mStrategy').innerText = 'Pipeline Routing Disrupted';
            document.getElementById('mLatency').innerText = '0.00s';

            const cachePill = document.getElementById('mCache');
            cachePill.innerText = 'FAIL';
            cachePill.className = 'metric-value status-ERROR';

            document.getElementById('sqlOutput').innerText = '/* PIPELINE ERROR EXCEPTION */\n' + data.error;

            document.getElementById('resultTable').innerHTML = `
                <thead><tr><th style="color: var(--accent-red);">Exception Telemetry Caught</th></tr></thead>
                <tbody><tr><td>${data.error}</td></tr></tbody>
            `;

            document.getElementById('overrideCard').classList.remove('hidden');
            document.getElementById('overrideSqlInput').value = data.sql || '';
            document.getElementById('overridePromptBackup').innerText = promptText;
        }
    })
    .catch(err => {
        document.getElementById('submitBtn').disabled = false;
        document.getElementById('loader').classList.add('hidden');
        alert('Critical server error. Check your console logs.');
        console.error(err);
    });
}

function renderTable(dataObj) {
    const table = document.getElementById('resultTable');
    table.innerHTML = '';

    if (!dataObj || dataObj.length === 0) {
        table.innerHTML = '<thead><tr><th>Empty Matrix Output</th></tr></thead><tbody><tr><td>Query ran successfully but returned 0 data frames.</td></tr></tbody>';
        return;
    }

    const headers = Object.keys(dataObj[0]);
    let headerHtml = '<tr>';
    headers.forEach(function(h) {
        headerHtml += '<th>' + h + '</th>';
    });
    headerHtml += '</tr>';

    const thead = document.createElement('thead');
    thead.innerHTML = headerHtml;
    table.appendChild(thead);

    const tbody = document.createElement('tbody');
    dataObj.forEach(function(row) {
        let rowHtml = '<tr>';
        headers.forEach(function(h) {
            let val = row[h];
            if (val === null || val === undefined) {
                val = 'NULL';
            }
            rowHtml += '<td>' + val + '</td>';
        });
        rowHtml += '</tr>';
        tbody.innerHTML += rowHtml;
    });
    table.appendChild(tbody);
}

function commitExpertOverride() {
    const fixedSql = document.getElementById('overrideSqlInput').value.trim();
    const originalPrompt = document.getElementById('overridePromptBackup').innerText;

    if (!fixedSql) return;

    document.getElementById('commitOverrideBtn').disabled = true;
    document.getElementById('loader').classList.remove('hidden');
    document.getElementById('tableWrapper').classList.add('hidden');

    fetch('/api/override', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: originalPrompt, sql: fixedSql })
    })
    .then(res => res.json())
    .then(data => {
        document.getElementById('commitOverrideBtn').disabled = false;
        document.getElementById('loader').classList.add('hidden');
        document.getElementById('tableWrapper').classList.remove('hidden');

        if (data.status === 'success') {
            const overrideCard = document.getElementById('overrideCard');
            if (overrideCard) {
                overrideCard.classList.add('hidden');
            }

            document.getElementById('mCache').innerText = 'FORCE SEED';
            document.getElementById('mCache').className = 'metric-value status-HIT';
            document.getElementById('mLatency').innerText = data.metrics.execution_time_sec.toFixed(4) + 's';
            document.getElementById('sqlOutput').innerText = data.sql;

            renderTable(data.data);
        } else {
            alert('Override Error: ' + data.error);
        }
    })
    .catch(err => {
        document.getElementById('commitOverrideBtn').disabled = false;
        document.getElementById('loader').classList.add('hidden');
        console.error(err);
    });
}
