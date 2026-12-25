// API Wrapper for PMML Organizational Management App
// Handles all HTTP requests with authentication

export const API_BASE = (window.location.port === '8000' || window.location.hostname.includes('railway.app')) ? '' : 'https://pmml-org-app-production.up.railway.app';

let currentToken = null;
let userRole = null;

// Set authentication token
export function setToken(token) {
    currentToken = token;
    if (token) {
        localStorage.setItem('pmml_token', token);
    } else {
        localStorage.removeItem('pmml_token');
    }
}

// Get authentication token
export function getToken() {
    if (!currentToken) {
        currentToken = localStorage.getItem('pmml_token');
    }
    return currentToken;
}

// Set user role
export function setRole(role) {
    userRole = role;
}

// Get user role
export function getRole() {
    if (!userRole) {
        userRole = localStorage.getItem('pmml_role');
    }
    return userRole;
}

// Check if user is authenticated
export function isAuthenticated() {
    return !!getToken();
}

// Check if user has specific role
export function hasRole(role) {
    return getRole() === role;
}

// Generic fetch with auth
async function fetchWithAuth(endpoint, options = {}) {
    const token = getToken();

    if (!token) {
        throw new Error('Not authenticated');
    }

    const headers = {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
        ...options.headers,
    };

    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers,
    });

    if (response.status === 401) {
        // Token might be invalid, clear it
        setToken(null);
        setRole(null);
        throw new Error('Authentication failed');
    }

    if (response.status === 403) {
        throw new Error('Access denied');
    }

    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Request failed');
    }

    return response.json();
}

// Public fetch without auth (for login/register)
async function fetchPublic(endpoint, options = {}) {
    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers: {
            'Content-Type': 'application/json',
            ...options.headers,
        },
    });
    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Request failed');
    }
    return response.json();
}

// Auth API methods
export const authApi = {
    register: (userData) => fetchPublic('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify(userData),
    }),

    login: (credentials) => fetchPublic('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify(credentials),
    }),

    getProfile: () => fetchWithAuth('/api/auth/me'),
};

// Admin API methods
export const adminApi = {
    getDashboard: () => fetchWithAuth('/api/admin/dashboard'),
    getUsers: (params = {}) => {
        const query = new URLSearchParams(params).toString();
        return fetchWithAuth(`/api/admin/users?${query}`);
    },
    createDepartment: (deptData) => fetchWithAuth('/api/admin/departments', {
        method: 'POST',
        body: JSON.stringify(deptData),
    }),
    approveMember: (memberId) => fetchWithAuth(`/api/admin/members/${memberId}/approve`, {
        method: 'POST',
    }),
    freezeMember: (memberId, reason) => fetchWithAuth(`/api/admin/members/${memberId}/freeze`, {
        method: 'POST',
        body: JSON.stringify({ reason }),
    }),
};

// Member API methods
export const memberApi = {
    register: (memberData) => fetchWithAuth('/api/members/register', {
        method: 'POST',
        body: JSON.stringify(memberData),
    }),

    getAll: (params = {}) => {
        const query = new URLSearchParams(params).toString();
        return fetchWithAuth(`/api/members/all?${query}`);
    },

    getProfile: (memberId) => fetchWithAuth(`/api/members/${memberId}`),

    updateProfile: (memberId, updates) => fetchWithAuth(`/api/members/${memberId}`, {
        method: 'PUT',
        body: JSON.stringify(updates),
    }),

    getAssignments: (memberId) => fetchWithAuth(`/api/members/${memberId}/assignments`),
};

// Hierarchy API methods
export const hierarchyApi = {
    getAllUnits: () => fetchWithAuth('/api/hierarchy/all'),

    createUnit: (unitData) => fetchWithAuth('/api/hierarchy/create', {
        method: 'POST',
        body: JSON.stringify(unitData),
    }),

    getUnit: (unitId) => fetchWithAuth(`/api/hierarchy/${unitId}`),

    getUnitsByLevel: (level) => fetchWithAuth(`/api/hierarchy/level/${level}`),
};

// Department API methods
export const departmentApi = {
    getAll: () => fetchWithAuth('/api/departments'),

    get: (deptId) => fetchWithAuth(`/api/departments/${deptId}`),

    create: (deptData) => fetchWithAuth('/api/departments/create', {
        method: 'POST',
        body: JSON.stringify(deptData),
    }),

    update: (deptId, updates) => fetchWithAuth(`/api/departments/${deptId}`, {
        method: 'PUT',
        body: JSON.stringify(updates),
    }),
};

// Assignment API methods
export const assignmentApi = {
    create: (assignmentData) => fetchWithAuth('/api/assignments/create', {
        method: 'POST',
        body: JSON.stringify(assignmentData),
    }),

    getByMember: (memberId) => fetchWithAuth(`/api/assignments/by-member/${memberId}`),

    getByGeographicUnit: (unitId) => fetchWithAuth(`/api/assignments/by-geographic-unit/${unitId}`),

    update: (assignmentId, updates) => fetchWithAuth(`/api/assignments/${assignmentId}`, {
        method: 'PUT',
        body: JSON.stringify(updates),
    }),
};

// Group API methods
export const groupApi = {
    getAll: () => fetchWithAuth('/api/groups/all'),

    create: (groupData) => fetchWithAuth('/api/groups/create', {
        method: 'POST',
        body: JSON.stringify(groupData),
    }),

    get: (groupId) => fetchWithAuth(`/api/groups/${groupId}`),

    addMember: (groupId, userId, role = 'member') => fetchWithAuth(`/api/groups/${group_id}/members`, {
        method: 'POST',
        body: JSON.stringify({ user_id: userId, role }),
    }),

    getMembers: (groupId) => fetchWithAuth(`/api/groups/${groupId}/members`),
};

// Message API methods
export const messageApi = {
    getMessages: (groupId) => fetchWithAuth(`/api/messages/${groupId}`),

    send: (messageData) => fetchWithAuth('/api/messages/send', {
        method: 'POST',
        body: JSON.stringify(messageData),
    }),

    react: (messageId, emoji) => fetchWithAuth(`/api/messages/${messageId}/react`, {
        method: 'POST',
        body: JSON.stringify({ emoji }),
    }),
};

// Search & Analytics API methods
export const searchApi = {
    searchMembers: (query) => fetchWithAuth(`/api/search/members?query=${encodeURIComponent(query)}`),

    searchDepartments: (query) => fetchWithAuth(`/api/search/departments?query=${encodeURIComponent(query)}`),

    getAnalytics: () => fetchWithAuth('/api/search/analytics/overview'),
};

// Utility functions
export const utils = {
    formatUrduDate: (dateString) => {
        if (!dateString) return '';
        const date = new Date(dateString);
        const options = { year: 'numeric', month: 'long', day: 'numeric' };
        return date.toLocaleDateString('ur-PK', options);
    },

    truncateText: (text, maxLength) => {
        if (!text) return '';
        return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
    },
};

// Export for global use
window.pmmlApi = {
    auth: authApi,
    admin: adminApi,
    member: memberApi,
    hierarchy: hierarchyApi,
    department: departmentApi,
    assignment: assignmentApi,
    group: groupApi,
    message: messageApi,
    search: searchApi,
    utils,
};