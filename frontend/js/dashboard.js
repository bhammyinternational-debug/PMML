import { getToken, setToken, setRole, authApi } from './api.js';

const token = getToken();
if (!token) {
    window.location.href = '/';
}

const headers = () => ({
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${getToken()}`,
});

let activeGroupId = null;
let currentUserRole = 'other';

// Tab switching
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(`tab-${btn.dataset.tab}`).classList.add('active');
    });
});

document.getElementById('logout-btn').addEventListener('click', () => {
    setToken(null);
    setRole(null);
    window.location.href = '/';
});

async function loadProfileAndStats() {
    try {
        const me = await authApi.getProfile();
        currentUserRole = me.role || 'other';
        document.getElementById('user-role').textContent = me.role;
        document.getElementById('user-name-display').textContent = me.full_name_ur || me.username;
        loadMembers();

        // Role-based UI restrictions
        if (currentUserRole !== 'central') {
            const auditBtn = document.querySelector('[data-tab="audit"]');
            if (auditBtn) auditBtn.style.display = 'none';
            const rpForm = document.getElementById('reset-password-form')?.closest('.card');
            if (rpForm) rpForm.style.display = 'none';
        }
        if (!['central', 'provincial'].includes(currentUserRole)) {
            const unitForm = document.getElementById('create-unit-form');
            if (unitForm) unitForm.style.display = 'none';
            const deptForm = document.getElementById('create-dept-form');
            if (deptForm) deptForm.style.display = 'none';
        }
        const scopeSel = document.getElementById('ann-scope');
        if (scopeSel && currentUserRole !== 'central') {
            const allowedScopes = {
                provincial: ['province', 'district', 'tehsil', 'department'],
                divisional: ['division', 'district', 'tehsil', 'department'],
                district: ['district', 'tehsil', 'department'],
                tehsil: ['tehsil', 'department'],
                uc: ['uc', 'department'],
                ward: ['ward', 'department'],
            }[currentUserRole] || [];
            Array.from(scopeSel.options).forEach(opt => {
                if (!allowedScopes.includes(opt.value)) opt.style.display = 'none';
            });
            if (allowedScopes.length) scopeSel.value = allowedScopes[0];
        }
        if (currentUserRole === 'other') {
            const annForm = document.getElementById('announcement-form')?.closest('.card');
            if (annForm) annForm.style.display = 'none';
            const regForm = document.getElementById('register-member-form')?.closest('.card');
            if (regForm) regForm.style.display = 'none';
            const voterAdd = document.getElementById('voter-add-form')?.closest('.card');
            if (voterAdd) voterAdd.style.display = 'none';
            const voterCsv = document.getElementById('voter-csv-form')?.closest('.card');
            if (voterCsv) voterCsv.style.display = 'none';
            const grpForm = document.getElementById('create-group-form')?.closest('.card');
            if (grpForm) grpForm.style.display = 'none';
        }

        if (me.role === 'central') {
            const res = await fetch('/api/admin/dashboard', { headers: headers() });
            if (res.ok) {
                const data = await res.json();
                document.getElementById('stat-members').textContent = data.stats.members ?? 0;
                document.getElementById('stat-departments').textContent = data.stats.departments ?? 0;
                document.getElementById('stat-units').textContent = data.stats.geographic_units ?? 0;
                document.getElementById('stat-pending').textContent = data.stats.pending_approvals ?? 0;
            }
        } else {
            const [mRes, dRes, hRes] = await Promise.all([
                fetch('/api/members/all', { headers: headers() }),
                fetch('/api/departments/all', { headers: headers() }),
                fetch('/api/hierarchy/all', { headers: headers() }),
            ]);
            const members = mRes.ok ? await mRes.json() : [];
            const depts = dRes.ok ? await dRes.json() : [];
            const units = hRes.ok ? await hRes.json() : [];
            document.getElementById('stat-members').textContent = members.length;
            document.getElementById('stat-departments').textContent = depts.length;
            document.getElementById('stat-units').textContent = units.length;
            document.getElementById('stat-pending').textContent = members.filter(m => m.status === 'Pending Approval').length;
        }
    } catch (e) {
        console.error(e);
    }
}

async function loadAnnouncements() {
    const el = document.getElementById('announcements-list');
    const res = await fetch('/api/announcements/all', { headers: headers() });
    if (!res.ok) { el.textContent = 'اعلانات لوڈ نہیں ہو سکے'; return; }
    const items = await res.json();
    el.innerHTML = items.length ? items.map(a => `
        <div class="list-item">
            <div>
                <strong>${a.title_ur}</strong> (${a.target_scope})
                <div>${a.content_ur}</div>
            </div>
            <small>${a.is_read ? 'پڑھا گیا' : 'نیا'}</small>
        </div>
    `).join('') : 'کوئی اعلان موجود نہیں';
}

document.getElementById('announcement-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const res = await fetch('/api/announcements/create', {
        method: 'POST',
        headers: headers(),
        body: JSON.stringify({
            title_ur: document.getElementById('ann-title').value,
            content_ur: document.getElementById('ann-content').value,
            target_scope: document.getElementById('ann-scope').value,
        }),
    });
    if (res.ok) {
        e.target.reset();
        loadAnnouncements();
    } else {
        alert('اعلان شائع کرنے میں خرابی');
    }
});

async function loadGroups() {
    const el = document.getElementById('groups-list');
    const res = await fetch('/api/groups/all', { headers: headers() });
    if (!res.ok) return;
    const groups = await res.json();
    el.innerHTML = groups.length ? groups.map(g => `
        <div class="list-item">
            <button class="btn-sm" onclick="window.selectGroup(${g.id}, '${g.name_ur || g.name_en || g.id}')">${g.name_ur || g.name_en || 'گروپ ' + g.id}</button>
        </div>
    `).join('') : 'کوئی گروپ نہیں';
}

window.selectGroup = async (groupId, name) => {
    activeGroupId = groupId;
    document.getElementById('active-group-title').textContent = name;
    const res = await fetch(`/api/messages/${groupId}`, { headers: headers() });
    const box = document.getElementById('chat-messages');
    if (!res.ok) { box.textContent = 'پیغامات لوڈ نہیں ہو سکے'; return; }
    const msgs = await res.json();
    box.innerHTML = msgs.map(m => `
        <div class="msg-bubble">
            <div>${m.content || ''}</div>
            <small>${m.created_at || ''}</small>
        </div>
    `).join('');
};

document.getElementById('create-group-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const params = new URLSearchParams({
        name_ur: document.getElementById('group-name').value,
        description: document.getElementById('group-desc').value,
    });
    const res = await fetch(`/api/groups/create?${params}`, {
        method: 'POST',
        headers: headers(),
    });
    if (res.ok) { e.target.reset(); loadGroups(); }
});

document.getElementById('send-message-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!activeGroupId) { alert('پہلے گروپ منتخب کریں'); return; }
    const fileInput = document.getElementById('msg-file');
    let fileUrl = null;
    if (fileInput.files.length > 0) {
        const fd = new FormData();
        fd.append('file', fileInput.files[0]);
        const up = await fetch('/api/files/upload', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${getToken()}` },
            body: fd,
        });
        if (up.ok) {
            const upData = await up.json();
            fileUrl = upData.url;
        }
    }
    const content = document.getElementById('msg-text').value + (fileUrl ? ` [فائل: ${fileUrl}]` : '');
    const res = await fetch('/api/messages/send', {
        method: 'POST',
        headers: headers(),
        body: JSON.stringify({ group_id: activeGroupId, content }),
    });
    if (res.ok) {
        e.target.reset();
        window.selectGroup(activeGroupId, document.getElementById('active-group-title').textContent);
    }
});

async function loadMembers() {
    const el = document.getElementById('members-list');
    const res = await fetch('/api/members/all', { headers: headers() });
    if (!res.ok) return;
    const members = await res.json();
    const canManageMembers = ['central', 'provincial', 'district'].includes(currentUserRole);
    el.innerHTML = members.map(m => `
        <div class="list-item">
            <div><strong>${m.full_name_ur}</strong> (${m.membership_number}) - <span style="color:#14532d;font-weight:bold;">${m.status}</span></div>
            ${canManageMembers ? `<div style="display:flex;gap:6px;">
                ${m.status === 'Pending Approval' ? `<button class="btn-sm" style="background:#16a34a;color:#fff;" onclick="window.approveMember(${m.id})">منظور کریں</button>` : ''}
                ${m.status === 'Active' ? `<button class="btn-sm" style="background:#dc2626;color:#fff;" onclick="window.freezeMember(${m.id})">منجمد کریں</button>` : ''}
                ${m.status === 'Frozen' ? `<button class="btn-sm" style="background:#2563eb;color:#fff;" onclick="window.unfreezeMember(${m.id})">فعال کریں</button>` : ''}
                ${currentUserRole === 'central' ? `<button class="btn-sm" style="background:#0f766e;color:#fff;" onclick="window.changeMemberRole(${m.id})">Make Admin</button>` : ''}
            </div>` : ''}
        </div>
    `).join('');
}

window.approveMember = async (id) => {
    const role = prompt('عہدہ منتخب کریں (other, ward, uc, tehsil, district, divisional, provincial):', 'other') || 'other';
    const params = new URLSearchParams({ role });
    const res = await fetch(`/api/admin/members/${id}/approve?${params}`, { method: 'POST', headers: headers() });
    if (res.ok) { loadMembers(); loadProfileAndStats(); } else { alert('منظوری میں خرابی'); }
};

window.freezeMember = async (id) => {
    const reason = prompt('منجمد کرنے کی وجہ درج کریں:') || 'انتظامی فیصلہ';
    const res = await fetch(`/api/admin/members/${id}/freeze?reason=${encodeURIComponent(reason)}`, { method: 'POST', headers: headers() });
    if (res.ok) { loadMembers(); loadProfileAndStats(); } else { alert('منجمد کرنے میں خرابی'); }
};

window.unfreezeMember = async (id) => {
    const params = new URLSearchParams({ member_id: id, new_status: 'Active', reason: 'دوبارہ فعال' });
    const res = await fetch(`/api/status/change-status?${params}`, {
        method: 'POST',
        headers: headers(),
    });
    if (res.ok) { loadMembers(); loadProfileAndStats(); } else { alert('فعال کرنے میں خرابی'); }
};

document.getElementById('register-member-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const res = await authApi.register({
        username: document.getElementById('mem-username').value,
        password: document.getElementById('mem-password').value,
        full_name_ur: document.getElementById('mem-fullname').value,
        mobile: document.getElementById('mem-mobile').value,
    });
    if (res.membership_number) {
        e.target.reset();
        loadMembers();
    }
});

async function loadHierarchyAndDepts() {
    const hRes = await fetch('/api/hierarchy/all', { headers: headers() });
    if (hRes.ok) {
        const units = await hRes.json();
        document.getElementById('hierarchy-list').innerHTML = units.map(u => `<div class="list-item">${u.name_ur} (${u.level})</div>`).join('');
        const parentSel = document.getElementById('unit-parent');
        if (parentSel) {
            parentSel.innerHTML = '<option value="">کس کے ماتحت؟ (اختیاری)</option>' +
                units.map(u => `<option value="${u.id}">${u.name_ur} (${u.level})</option>`).join('');
        }
    }
    const dRes = await fetch('/api/departments/all', { headers: headers() });
    if (dRes.ok) {
        const depts = await dRes.json();
        document.getElementById('departments-list').innerHTML = depts.map(d => `<div class="list-item">${d.name_ur} (${d.name_en})</div>`).join('');
    }
}

document.getElementById('create-unit-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const params = new URLSearchParams({
        name_ur: document.getElementById('unit-name-ur').value,
        name_en: document.getElementById('unit-name-en').value,
        level: document.getElementById('unit-level').value,
    });
    const parentId = document.getElementById('unit-parent')?.value;
    if (parentId) params.append('parent_id', parentId);
    const res = await fetch(`/api/hierarchy/create?${params}`, {
        method: 'POST',
        headers: headers(),
    });
    if (res.ok) {
        e.target.reset();
        loadHierarchyAndDepts();
        loadProfileAndStats();
    } else {
        alert('یونٹ شامل کرنے میں خرابی');
    }
});

document.getElementById('create-dept-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const params = new URLSearchParams({
        name_ur: document.getElementById('dept-name-ur').value,
        name_en: document.getElementById('dept-name-en').value,
    });
    const res = await fetch(`/api/departments/create?${params}`, {
        method: 'POST',
        headers: headers(),
    });
    if (res.ok) {
        e.target.reset();
        loadHierarchyAndDepts();
        loadProfileAndStats();
    } else {
        alert('شعبہ شامل کرنے میں خرابی');
    }
});

async function loadAuditLogs() {
    const el = document.getElementById('audit-logs-list');
    const res = await fetch('/api/admin/audit-logs', { headers: headers() });
    if (!res.ok) { el.textContent = 'صرف مرکزی ایڈمن کے لیے'; return; }
    const logs = await res.json();
    el.innerHTML = logs.length ? logs.map(l => `<div class="list-item">${l.action} - ${l.created_at}</div>`).join('') : 'کوئی لاگ موجود نہیں';
}

loadProfileAndStats();
loadAnnouncements();
loadGroups();
loadMembers();
loadHierarchyAndDepts();
loadAuditLogs();


document.getElementById('voter-search-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const q = document.getElementById('voter-search-q').value;
    const res = await fetch(`/api/phase3/voters/search?q=${encodeURIComponent(q)}`, { headers: headers() });
    const el = document.getElementById('voter-results');
    if (!res.ok) { el.textContent = 'تلاش میں خرابی'; return; }
    const rows = await res.json();
    el.innerHTML = rows.length ? rows.map(v => `
        <div class="list-item">
            <div><strong>${v.full_name_ur}</strong> | CNIC: ${v.cnic} | بلاک کوڈ: ${v.block_code}</div>
            <small>${v.polling_station_ur || ''}</small>
        </div>
    `).join('') : 'کوئی ریکارڈ نہیں ملا';
});

document.getElementById('voter-add-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const res = await fetch('/api/phase3/voters/add', {
        method: 'POST',
        headers: headers(),
        body: JSON.stringify({
            cnic: document.getElementById('v-cnic').value,
            block_code: document.getElementById('v-block').value,
            full_name_ur: document.getElementById('v-name').value,
            polling_station_ur: document.getElementById('v-station').value,
        }),
    });
    if (res.ok) {
        e.target.reset();
        alert('ووٹر ریکارڈ محفوظ ہو گیا');
    } else {
        alert('ریکارڈ محفوظ کرنے میں خرابی');
    }
});


document.getElementById('voter-csv-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const fileInput = document.getElementById('v-csv-file');
    if (!fileInput.files.length) return;
    const fd = new FormData();
    fd.append('block_code', document.getElementById('v-csv-block').value.trim());
    fd.append('file', fileInput.files[0]);
    const statusEl = document.getElementById('csv-import-status');
    statusEl.textContent = 'اپ لوڈ ہو رہا ہے...';
    const res = await fetch('/api/phase3/voters/import-csv', {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${getToken()}` },
        body: fd,
    });
    if (res.ok) {
        const data = await res.json();
        statusEl.textContent = `کامیاب: ${data.imported} ریکارڈز محفوظ، ${data.skipped} نظرانداز`;
        e.target.reset();
    } else {
        statusEl.textContent = 'فائل اپ لوڈ کرنے میں خرابی';
    }
});


document.getElementById('reset-password-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const res = await fetch('/api/auth/reset-password', {
        method: 'POST',
        headers: headers(),
        body: JSON.stringify({
            username: document.getElementById('rp-username').value.trim(),
            new_password: document.getElementById('rp-password').value,
        }),
    });
    if (res.ok) {
        e.target.reset();
        alert('پاس ورڈ کامیابی سے تبدیل کر دیا گیا');
    } else {
        alert('پاس ورڈ تبدیل کرنے میں خرابی');
    }
});


let makeAdminMemberId = null;

window.changeMemberRole = async (id) => {
    makeAdminMemberId = id;
    const unitSel = document.getElementById('ma-unit');
    if (unitSel.options.length <= 1) {
        const res = await fetch('/api/hierarchy/all', { headers: headers() });
        if (res.ok) {
            const units = await res.json();
            unitSel.innerHTML = '<option value="">متعلقہ یونٹ منتخب کریں</option>' +
                units.map(u => `<option value="${u.id}">${u.name_ur} (${u.level})</option>`).join('');
        }
    }
    document.getElementById('make-admin-modal').style.display = 'flex';
};

document.getElementById('ma-cancel-btn').addEventListener('click', () => {
    document.getElementById('make-admin-modal').style.display = 'none';
});

document.getElementById('ma-save-btn').addEventListener('click', async () => {
    if (!makeAdminMemberId) return;
    const role = document.getElementById('ma-role').value;
    const unitId = document.getElementById('ma-unit').value;
    const params = new URLSearchParams({ role });
    if (unitId) params.append('unit_id', unitId);
    const res = await fetch(`/api/admin/members/${makeAdminMemberId}/set-role?${params}`, {
        method: 'POST',
        headers: headers(),
    });
    document.getElementById('make-admin-modal').style.display = 'none';
    if (res.ok) { alert('ایڈمن مقرر کر دیا گیا'); loadMembers(); } else { alert('ایڈمن مقرر کرنے میں خرابی'); }
});
