/**
 * CAMPUS VIZHA - CORE JAVASCRIPT
 * Integrated with Django REST API backend.
 * UI, theme, chatbot, and slideshow logic are UNCHANGED.
 * Only auth/data functions now call the Django API instead of localStorage.
 */

// ---------------------------------------------------------------------------
// UTILITY: Cookie Helpers
// ---------------------------------------------------------------------------
function setCookie(name, value, days) {
    let expires = "";
    if (days) {
        const date = new Date();
        date.setTime(date.getTime() + (days * 24 * 60 * 60 * 1000));
        expires = "; expires=" + date.toUTCString();
    }
    document.cookie = name + "=" + (value || "") + expires + "; path=/; SameSite=Lax";
}

function getCookie(name) {
    const nameEQ = name + "=";
    const ca = document.cookie.split(';');
    for (let i = 0; i < ca.length; i++) {
        let c = ca[i];
        while (c.charAt(0) == ' ') c = c.substring(1, c.length);
        if (c.indexOf(nameEQ) == 0) return c.substring(nameEQ.length, c.length);
    }
    return null;
}

function eraseCookie(name) {
    document.cookie = name + '=; Path=/; Expires=Thu, 01 Jan 1970 00:00:01 GMT;';
}

// ---------------------------------------------------------------------------
// UTILITY: CSRF Helper (required for DRF Session Auth POST requests)
// ---------------------------------------------------------------------------
function getCsrfToken() {
    return getCookie('csrftoken');
}

async function apiPost(url, data) {
    const csrfToken = getCsrfToken();
    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken || '',
        },
        credentials: 'same-origin',
        body: JSON.stringify(data),
    });
    return response;
}

async function apiGet(url) {
    const response = await fetch(url, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
    });
    return response;
}

async function apiPatch(url, data) {
    const csrfToken = getCsrfToken();
    const response = await fetch(url, {
        method: 'PATCH',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken || '',
        },
        credentials: 'same-origin',
        body: JSON.stringify(data),
    });
    return response;
}


// ---------------------------------------------------------------------------
// 1. REGISTRATION (register.html)
// ---------------------------------------------------------------------------
async function registerUser() {
    const name     = document.getElementById('regName').value.trim();
    const email    = document.getElementById('regEmail').value.trim();
    const password = document.getElementById('regPassword').value;
    const role     = document.getElementById('regRole').value;

    if (!name || !email || !password || !role) {
        alert('Please fill all fields!');
        return;
    }

    // username = email prefix
    const username = email.split('@')[0];

    try {
        const res = await apiPost('/api/register/', { name, username, email, password, role });
        const data = await res.json();

        if (res.ok) {
            if (data.pending) {
                alert(data.message);
                window.location.href = '/login/';
                return;
            }
            // Store minimal info in Cookies for client-side UI rendering
            setCookie('isLoggedIn', 'true', 7);
            setCookie('userRole', data.user.role, 7);
            setCookie('userName', data.user.name || data.user.username, 7);
            
            // Cleanup legacy localStorage
            localStorage.removeItem('isLoggedIn');
            localStorage.removeItem('userRole');
            localStorage.removeItem('userName');

            window.location.href = '/';
        } else {
            const errorMsg = Object.values(data).flat().join('\n');
            alert('Registration failed:\n' + errorMsg);
        }
    } catch (err) {
        alert('Network error. Is the Django server running?\n' + err.message);
    }
}


// ---------------------------------------------------------------------------
// 2. LOGIN (login.html)
// ---------------------------------------------------------------------------
async function loginUser() {
    const username = document.getElementById('username').value.trim();
    const password = document.getElementById('password').value;
    const role     = document.getElementById('role').value;

    if (!username || !password || !role) {
        alert('Please fill all fields!');
        return;
    }

    const errorDiv = document.getElementById('loginError');
    if (errorDiv) { errorDiv.style.display = 'none'; errorDiv.innerText = ''; }

    try {
        const res  = await apiPost('/api/login/', { username, password, role });
        const data = await res.json();

        if (res.ok) {
            // Set cookies for session persistence (7 days)
            setCookie('isLoggedIn', 'true', 7);
            setCookie('userRole', data.user.role, 7);
            setCookie('userName', data.user.name || data.user.username, 7);
            
            // Cleanup legacy localStorage
            localStorage.removeItem('isLoggedIn');
            localStorage.removeItem('userRole');
            localStorage.removeItem('userName');

            window.location.href = '/';
        } else {
            const msg = data.error || 'Login failed. Check your credentials.';
            if (errorDiv) {
                errorDiv.innerText = msg;
                errorDiv.style.display = 'block';
                // Shake effect for feedback
                document.getElementById('loginForm').classList.add('shake');
                setTimeout(() => document.getElementById('loginForm').classList.remove('shake'), 400);
            } else {
                alert(msg);
            }
        }
    } catch (err) {
        const netErr = 'Network error. Is the Django server running?\n' + err.message;
        if (errorDiv) {
            errorDiv.innerText = netErr;
            errorDiv.style.display = 'block';
        } else {
            alert(netErr);
        }
    }
}

// Google OAuth callback — still supported; sends data to backend
async function handleCredentialResponse(response) {
    const role = document.getElementById('role').value;
    if (!role) {
        alert('Please select your Role before using Google Login!');
        return;
    }
    const payload = parseJwt(response.credential);
    authenticateSSOPayload(payload, role);
}

function parseJwt(token) {
    var base64Url = token.split('.')[1];
    var base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    var jsonPayload = decodeURIComponent(atob(base64).split('').map(function(c) {
        return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
    }).join(''));
    return JSON.parse(jsonPayload);
}

// Simulated SSO click for demo & development without actual Google Client IDs
function triggerMockGoogleSSO() {
    const role = document.getElementById('role').value;
    if (!role) {
        alert('Please select your Role before using Google Login!');
        return;
    }
    // Hardcoded demo payload representing a JWT payload from Google Identity
    const mockPayload = {
        email: "student@campusvizha.edu",
        name: "Student (Google SSO)",
        picture: "https://mdbcdn.b-cdn.net/img/Photos/new-templates/bootstrap-chat/ava3.webp",
        sub: "mock_google_id_12345"
    };

    // Pretend we decoded this from response.credential
    authenticateSSOPayload(mockPayload, role);
}

// Extracted from handleCredentialResponse for reuse
async function authenticateSSOPayload(payload, role) {
    try {
        const res = await apiPost('/api/login/', {
            username: payload.email.split('@')[0],
            email: payload.email,
            password: '', // Handled by SSO logic now natively
            role: role,
            sso: true
        });
        const data = await res.json();
        
        if (res.ok) {
            setCookie('isLoggedIn', 'true', 7);
            setCookie('userRole', data.user.role, 7);
            setCookie('userName', data.user.name || data.user.username, 7);
            if (payload.picture) setCookie('userImage', payload.picture, 7);
            window.location.href = '/';
        } else if (data.sso_new || (data.error && data.error.includes("register"))) {
            // Fallback: register user via Google data natively
            const regRes = await apiPost('/api/register/', {
                name: payload.name,
                username: payload.email.split('@')[0],
                email: payload.email,
                password: payload.sub.substring(0, 16) + 'Aa1@', // Secure randomish password for SSO users
                role: role,
            });
            const regData = await regRes.json();
            if (regRes.ok) {
                setCookie('isLoggedIn', 'true', 7);
                setCookie('userRole', regData.user.role, 7);
                setCookie('userName', regData.user.name || regData.user.username, 7);
                if (payload.picture) setCookie('userImage', payload.picture, 7);
                window.location.href = '/';
            } else {
                alert('Google SSO registration failed. Please try standard login.');
            }
        } else {
            alert(data.error || 'Google login failed. Please try again.');
        }
    } catch (err) {
        alert('Network error: ' + err.message);
    }
}



// ---------------------------------------------------------------------------
// 3. LOGOUT & SESSION
// ---------------------------------------------------------------------------
async function logoutUser() {
    try {
        await apiPost('/api/logout/', {});
    } catch (e) {
        // Even if API call fails, clear local state
    }
    eraseCookie('isLoggedIn');
    eraseCookie('userRole');
    eraseCookie('userName');
    eraseCookie('userImage');
    window.location.href = '/login/';
}

function checkAuth() {
    const isLoggedIn = getCookie('isLoggedIn');
    const role       = getCookie('userRole');
    const dash       = document.getElementById('nav-dashboard');
    const loginLink  = document.getElementById('nav-login');
    const logoutLink = document.getElementById('nav-logout');
    const profileLink = document.getElementById('nav-profile');

    if (isLoggedIn === 'true') {
        if (loginLink)  loginLink.style.display  = 'none';
        if (logoutLink) logoutLink.style.display = 'block';
        if (profileLink) profileLink.style.display = 'block';
        
        if (dash) {
            dash.style.display = 'block';
            const dashUrls = {
                student:   '/student-dashboard/',
                organizer: '/organizer-dashboard/',
                admin:     '/admin-dashboard/',
            };
            dash.querySelector('a').href = dashUrls[role] || '/';
        }
    } else {
        if (loginLink)  loginLink.style.display  = 'block';
        if (logoutLink) logoutLink.style.display = 'none';
        if (profileLink) profileLink.style.display = 'none';
        if (dash)       dash.style.display        = 'none';
    }
}


// ---------------------------------------------------------------------------
// 4. PAGE SPECIFIC LOGIC
// ---------------------------------------------------------------------------
document.addEventListener('DOMContentLoaded', function () {
    checkAuth();

    // Auto-update certificate name if on that page
    const savedName = getCookie('userName');
    const certInput = document.getElementById('studentName');
    const certText  = document.getElementById('certName');
    if (savedName && certInput && certText) {
        certInput.value    = savedName;
        certText.innerText = savedName;
    }
});

function generateCertificate() {
    const name = document.getElementById('studentName').value;
    if (name.trim() !== '') {
        document.getElementById('certName').innerText = name;
    }
}

async function submitFeedback() {
    const message = document.getElementById('feedbackMessage').value.trim();
    const rating = document.getElementById('feedbackRating').value;
    const name = getCookie('userName') || 'Student';
    const email = getCookie('userEmail') || '';

    if (!message) {
        alert('Please enter your feedback!');
        return;
    }

    try {
        const res = await apiPost('/api/feedback/', {
            name: name,
            email: email,
            message: message,
            rating: parseInt(rating)
        });
        
        if (res.ok) {
            alert('Thank you for your feedback!');
            closeFeedbackModal();
        } else {
            alert('Failed to submit feedback. Please try again.');
        }
    } catch (err) {
        alert('Error: ' + err.message);
    }
}

function openFeedbackModal(eventName) {
    const modal = document.getElementById('feedbackModal');
    if (modal) {
        document.getElementById('feedbackEventName').innerText = eventName;
        modal.style.display = 'flex';
    }
}

function closeFeedbackModal() {
    const modal = document.getElementById('feedbackModal');
    if (modal) {
        modal.style.display = 'none';
        document.getElementById('feedbackForm').reset();
    }
}



// ---------------------------------------------------------------------------
// 5. ORGANIZER: Submit Event → POST /api/events/
// ---------------------------------------------------------------------------
async function submitEvent() {
    const name     = document.getElementById('eventName').value.trim();
    const date     = document.getElementById('eventDate').value;
    const venue    = document.getElementById('eventVenue').value.trim();
    const desc     = document.getElementById('eventDesc').value.trim();
    const category = document.getElementById('eventCategory') ? document.getElementById('eventCategory').value : 'General';
    const type     = document.getElementById('eventType') ? document.getElementById('eventType').value : 'Free';

    let price = 0;
    if (type === 'Paid') {
        price = parseInt(document.getElementById('eventPrice').value);
        if (isNaN(price) || price <= 0) {
            alert('Please enter a valid ticket price!');
            return;
        }
    }

    const deadline = document.getElementById('eventDeadline')?.value;

    if (!name || !date || !venue || !desc || !category || !deadline) {
        alert('Please fill all fields including Registration Deadline!');
        return;
    }

    try {
        const res  = await apiPost('/api/events/', { name, date, venue, description: desc, category, type, price, reg_deadline: deadline });
        const data = await res.json();

        if (res.ok) {
            alert(`Success! The event '${name}' has been submitted for Admin approval.`);
            document.getElementById('eventForm').reset();
            if (typeof loadManagedEvents === 'function') loadManagedEvents();
        } else {
            const errorMsg = Object.values(data).flat().join('\n');
            alert('Failed to submit event:\n' + errorMsg);
        }
    } catch (err) {
        alert('Network error: ' + err.message);
    }
}


// ---------------------------------------------------------------------------
// 6. CHATBOT LOGIC (Global & Dynamic)
// ---------------------------------------------------------------------------
function initChatbot() {
    if (document.getElementById('chat-bubble')) return;

    // 1. Create Bubble
    const bubble = document.createElement('div');
    bubble.id = 'chat-bubble';
    bubble.innerHTML = '💬';
    bubble.onclick = toggleChat;
    document.body.appendChild(bubble);

    // 2. Create Popup
    const popup = document.createElement('div');
    popup.id = 'chat-popup';
    popup.className = 'chat-container';
    popup.style.display = 'none';
    popup.innerHTML = `
        <div class="chat-header">
            <span>Campus Vizha Assistant</span>
            <button onclick="toggleChat()" class="close-chat">✖</button>
        </div>
        <div id="chat-content" class="chat-body">
            <p class="bot-msg"><b>Assistant:</b> Hello! I'm here to help you navigate Campus Vizha. Ask me about events, logins, or certificates!</p>
        </div>
        <div class="chat-footer">
            <input id="userInput" type="text" placeholder="Type a question..." onkeypress="if(event.key === 'Enter') chatbotReply()">
            <button class="send-btn" onclick="chatbotReply()">Send</button>
        </div>
    `;
    document.body.appendChild(popup);
}

function initCookieConsent() {
    if (getCookie('cookieConsent')) return;

    const banner = document.createElement('div');
    banner.id = 'cookie-consent-banner';
    banner.style = `
        position: fixed; bottom: 20px; left: 20px; right: 20px; 
        background: var(--glass-bg); backdrop-filter: blur(20px);
        border: 1px solid var(--glass-border); border-radius: 15px;
        padding: 20px; display: flex; justify-content: space-between;
        align-items: center; z-index: 3000; box-shadow: var(--glass-shadow);
        animation: slideIn 0.5s ease-out; max-width: 1200px; margin: 0 auto;
    `;
    banner.innerHTML = `
        <div style="color: var(--text-main); font-size: 14px; max-width: 80%;">
            🍪 <strong>We use cookies!</strong> Campus Vizha uses cookies to ensure you get the best experience on our platform, including secure session management and personalized dashboards.
        </div>
        <button class="btn" style="padding: 10px 25px; font-size: 13px;" onclick="acceptCookies()">Accept All</button>
    `;
    document.body.appendChild(banner);
}

function acceptCookies() {
    setCookie('cookieConsent', 'true', 365);
    const banner = document.getElementById('cookie-consent-banner');
    if (banner) banner.style.display = 'none';
}

function toggleChat() {
    const chatPopup = document.getElementById('chat-popup');
    if (!chatPopup) return;
    if (chatPopup.style.display === 'none' || chatPopup.style.display === '') {
        chatPopup.style.display = 'flex';
        setTimeout(() => { 
            const inp = document.getElementById('userInput');
            if (inp) inp.focus(); 
        }, 100);
    } else {
        chatPopup.style.display = 'none';
    }
}

function chatbotReply() {
    const inputField = document.getElementById('userInput');
    const chatBody   = document.getElementById('chat-content');
    if (!inputField || !chatBody) return;

    const userText = inputField.value.trim();
    if (userText === '') return;

    const userMsgDiv = document.createElement('div');
    userMsgDiv.className  = 'user-msg';
    userMsgDiv.innerText  = userText;
    chatBody.appendChild(userMsgDiv);
    inputField.value = '';
    chatBody.scrollTop = chatBody.scrollHeight;

    setTimeout(() => {
        const botMsgDiv = document.createElement('div');
        botMsgDiv.className = 'bot-msg';

        const textLower = userText.toLowerCase();
        let reply = "I'm your Campus Vizha guide! Ask me about 'events', 'registration', or 'certificates'.";

        if (textLower.includes('event') || textLower.includes('when')) {
            reply = 'We have many upcoming events like Tech Fest 2026. Please check the Events tab on the menu!';
        } else if (textLower.includes('register') || textLower.includes('join')) {
            reply = "To register, log into your Student account, go to the Events page, and hit 'Register Now'.";
        } else if (textLower.includes('certificate') || textLower.includes('cert')) {
            reply = 'You can download your certificate from your Dashboard once the organizer approves your participation.';
        } else if (textLower.includes('organizer') || textLower.includes('host')) {
            reply = 'Organizers can submit events for Admin review from the Organizer Dashboard.';
        } else if (textLower.includes('hi') || textLower.includes('hello')) {
            reply = 'Hello! Welcome to Campus Vizha. How can I assist you with your campus experience today?';
        }

        botMsgDiv.innerText = reply;
        chatBody.appendChild(botMsgDiv);
        chatBody.scrollTop = chatBody.scrollHeight;
    }, 600);
}


// ---------------------------------------------------------------------------
// 7. THEME TOGGLES (unchanged - pure frontend)
// ---------------------------------------------------------------------------
function toggleTheme() {
    const root = document.documentElement;
    if (root.classList.contains('light-mode')) {
        root.classList.remove('light-mode');
        setCookie('themePreference', 'dark', 365);
        updateThemeIcon('dark');
    } else {
        root.classList.add('light-mode');
        setCookie('themePreference', 'light', 365);
        updateThemeIcon('light');
    }
}
function togglePassword(inputId, iconElement) {
    const field = document.getElementById(inputId);
    if (!field) return;
    if (field.type === 'password') {
        field.type = 'text';
        iconElement.innerText = '👁️'; // Open eye
    } else {
        field.type = 'password';
        iconElement.innerText = '👁️‍🗨️'; // Closed/Alternate eye or just 👁️
    }
}
function updateThemeIcon(theme) {
    const icons = document.querySelectorAll('.theme-icon');
    icons.forEach(icon => {
        icon.innerText = theme === 'light' ? '🌙' : '☀️';
    });
}

// Auto-apply theme instantly to prevent white-flash
(function () {
    const savedTheme = getCookie('themePreference') || 'dark';
    if (savedTheme === 'light') {
        document.documentElement.classList.add('light-mode');
    }
})();

// ---------------------------------------------------------------------------
// 8. DYNAMIC BACKGROUND INTERACTION
// ---------------------------------------------------------------------------
document.addEventListener('mousemove', (e) => {
    // Smoother performance via requestAnimationFrame
    requestAnimationFrame(() => {
        document.documentElement.style.setProperty('--cursor-x', `${e.clientX}px`);
        document.documentElement.style.setProperty('--cursor-y', `${e.clientY}px`);
    });
});

document.addEventListener('DOMContentLoaded', () => {
    checkAuth(); // Update navbar based on login state
    const savedTheme = getCookie('themePreference') || 'dark';
    updateThemeIcon(savedTheme);
    initChatbot(); // Initialize chatbot on all pages
    initCookieConsent(); // Initialize cookie consent banner
});