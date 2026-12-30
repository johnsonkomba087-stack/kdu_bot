const $ = id => document.getElementById(id);
const messages = $('messages'), input = $('input'), send = $('send');
const EXAMPLES = ['How much is tuition?', 'What scholarships can I get?', 'Can I work part time?', 'What are the dorm rules?'];
let chats = [];
try { chats = JSON.parse(localStorage.getItem('kdu-chats')) || []; } catch {}
let current = null, controller = null;

const save = () => { try { localStorage.setItem('kdu-chats', JSON.stringify(chats.slice(0, 30))); } catch {} };
const escapeHtml = t => t.replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);

// Safe mini-Markdown: everything is escaped before any tag is added.
function render(text) {
    let html = '', list = null;
    const close = () => { if (list) html += `</${list}>`; list = null; };
    let rows = [];
    const table = () => {
        if (rows.length) html += '<div class="scroll"><table>' + rows.map((r, i) =>
            '<tr>' + r.map(c => i ? `<td>${c}</td>` : `<th>${c}</th>`).join('') + '</tr>').join('') + '</table></div>';
        rows = [];
    };
    for (const raw of text.split('\n')) {
        const line = escapeHtml(raw.trim()).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
        if (line.startsWith('|')) {
            close();
            if (!/^[|\s:-]+$/.test(line)) rows.push(line.replace(/^\||\|$/g, '').split('|').map(c => c.trim()));
            continue;
        }
        table();
        if (/^-{3,}$/.test(line)) { close(); continue; }
        const item = line.match(/^(?:([-*•])|\d{1,2}\.)\s+(.*)/);
        if (item) {
            const tag = item[1] ? 'ul' : 'ol';
            if (list !== tag) { close(); html += `<${tag}>`; list = tag; }
            html += `<li>${item[2]}</li>`;
            continue;
        }
        close();
        const heading = line.match(/^#{1,4}\s+(.*)/);
        if (heading) html += `<p><strong>${heading[1]}</strong></p>`;
        else if (line) html += `<p>${line}</p>`;
    }
    close();
    table();
    return html;
}

function bubble(message) {
    const el = document.createElement('div');
    el.className = message.role;
    fill(el, message);
    messages.append(el);
    return el;
}

function fill(el, message) {
    if (message.role === 'user') { el.textContent = message.content; return; }
    el.innerHTML = render(message.content || 'Thinking…');
    if (message.sources?.length) {
        const note = document.createElement('span');
        note.className = 'sources';
        note.textContent = 'Sources: ' + message.sources.join(', ');
        el.append(note);
    }
    if (message.content) {
        const copy = document.createElement('button');
        copy.className = 'copy';
        copy.textContent = 'Copy';
        copy.onclick = () => navigator.clipboard?.writeText(message.content).then(() => copy.textContent = 'Copied');
        el.append(copy);
    }
}

function show() {
    messages.innerHTML = '';
    if (current) current.messages.forEach(bubble);
    else {
        messages.innerHTML = '<div class="welcome"><h1>How can I help you at KDU?</h1></div>';
        EXAMPLES.forEach(q => {
            const b = document.createElement('button');
            b.textContent = q;
            b.onclick = () => ask(q);
            messages.firstChild.append(b);
        });
    }
    $('chatList').replaceChildren(...chats.map(chat => {
        const b = document.createElement('button');
        b.textContent = chat.title;
        b.setAttribute('aria-current', chat === current);
        b.onclick = () => { controller?.abort(); current = chat; show(); };
        return b;
    }));
}

async function ask(question) {
    if (controller) return;
    if (!current) { current = { title: question.slice(0, 40), messages: [] }; chats.unshift(current); }
    const chat = current;
    const history = chat.messages.slice(-6).map(({ role, content }) => ({ role, content }));
    const reply = { role: 'assistant', content: '', sources: [] };
    chat.messages.push({ role: 'user', content: question }, reply);
    show();
    const el = messages.lastChild;
    controller = new AbortController();
    send.textContent = 'Stop';
    try {
        const res = await fetch('/api/chat', {
            method: 'POST', signal: controller.signal,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: question, history })
        });
        if (!res.ok) throw new Error(res.status);
        const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
        let buffer = '';
        for (;;) {
            const { value, done } = await reader.read();
            if (done) break;
            const lines = (buffer + value).split('\n');
            buffer = lines.pop();
            for (const line of lines) {
                const event = JSON.parse(line);
                if (event.sources) reply.sources = event.sources;
                if (event.text) reply.content += event.text;
            }
            fill(el, reply);
            messages.scrollTop = messages.scrollHeight;
        }
    } catch (error) {
        reply.content += error.name === 'AbortError' ? '\n\nStopped.' : '\n\nCould not reach the server. Check that it is running.';
        fill(el, reply);
    }
    controller = null;
    send.textContent = 'Send';
    save();
}

$('form').onsubmit = e => {
    e.preventDefault();
    if (controller) return controller.abort();
    const q = input.value.trim();
    if (q) { input.value = ''; ask(q); }
};
input.onkeydown = e => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); if (!controller) $('form').requestSubmit(); }
};
$('newChat').onclick = () => { controller?.abort(); current = null; show(); input.focus(); };
show();
