// Authentication Module for PMML Organizational Management App
// Handles login, registration, token management, and user state

// Check if user is already authenticated
export function checkAuthStatus() {
    const token = localStorage.getItem('pmml_token');
    const role = localStorage.getItem('pmml_role');

    if (token && role) {
        // Token exists, verify it's valid
        // In a real app, you might decode the JWT to verify
        console.log('User already authenticated:', role);
        return { isAuthenticated: true, role };
    }

    return { isAuthenticated: false, role: null };
}

// Login function
export async function login(username, password) {
    try {
        const response = await fetch(`${API_BASE}/api/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ username, password }),
        });

        const data = await response.json();

        if (response.ok) {
            // Store token and role
            localStorage.setItem('pmml_token', data.access_token);
            localStorage.setItem('pmml_role', data.role || 'other');

            // Update global state
            currentToken = data.access_token;
            userRole = data.role || 'other';

            return { success: true, userData: data };
        } else {
            return { success: false, error: data.detail || 'Login failed' };
        }
    } catch (error) {
        console.error('Login error:', error);
        return { success: false, error: error.message || 'Network error' };
    }
}

// Logout function
export function logout() {
    // Remove tokens from localStorage
    localStorage.removeItem('pmml_token');
    localStorage.removeItem('pmml_role');

    // Clear global state
    currentToken = null;
    userRole = null;

    // Redirect to login page
    window.location.href = 'index.html';
}

// Get current user info
export function getCurrentUser() {
    const token = getToken();
    const role = getRole();

    if (!token || !role) {
        return null;
    }

    // Decode JWT token to get user info
    try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        return {
            id: payload.sub,
            username: payload.username || '',
            role: role,
            isActive: true,
        };
    } catch (error) {
        console.error('Token decode error:', error);
        return null;
    }
}

// Get user role
export function getUserRole() {
    return userRole || localStorage.getItem('pmml_role') || null;
}

// Check if user has specific role
export function isRole(role) {
    return getUserRole() === role;
}

// Check if user can access specific feature
export function canAccess(roleRequired) {
    const userRole = getUserRole();
    if (!userRole) return false;

    // Define role hierarchy
    const roleHierarchy = {
        central: ['central', 'provincial', 'divisional', 'district', 'tehsil', 'uc', 'ward', 'department_head', 'other'],
        provincial: ['provincial', 'divisional', 'district', 'tehsil', 'uc', 'ward', 'department_head', 'other'],
        district: ['district', 'tehsil', 'uc', 'ward', 'department_head', 'other'],
        tehsil: ['tehsil', 'uc', 'ward', 'department_head', 'other'],
        uc: ['uc', 'ward', 'department_head', 'other'],
        ward: ['ward', 'department_head', 'other'],
        department_head: ['department_head', 'other'],
        other: ['other'],
    };

    return roleHierarchy[userRole] && roleHierarchy[userRole].includes(roleRequired);
}

// Export for global use
window.pmmlAuth = {
    checkAuthStatus,
    login,
    logout,
    getCurrentUser,
    getUserRole,
    isRole,
    canAccess,
};