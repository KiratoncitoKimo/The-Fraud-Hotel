const API_BASE_URL = 'http://127.0.0.1:5001';
let authToken = null;

const MIN_LOGIN_LENGTH = 5;
const MAX_LOGIN_LENGTH = 20;
const MIN_PASSWORD_LENGTH = 7;
const MAX_PASSWORD_LENGTH = 16;
const SPECIAL_CHARACTERS_REGEX = /[!@#$%^&*(),.?":{}|<>]/;

function writeLog(elementId, title, data) {
    const consoleBox = document.getElementById(elementId);
    const timestamp = new Date().toLocaleTimeString();
    const formatted = typeof data === 'object' ? JSON.stringify(data, null, 2) : data;
    consoleBox.innerText = `[${timestamp}]\n${title}\n${formatted}\n\n` + consoleBox.innerText;
}

function clearDebug(elementId) {
    document.getElementById(elementId).innerText = '...';
}

function getAuthHeaders() {
    const headers = { 'Content-Type': 'application/json' };
    if (authToken) {
        headers['Authorization'] = `Bearer ${authToken}`;
    }
    return headers;
}

// ---------- TEST ----------

async function sendRequest() {
    const name = document.getElementById('nameInput').value;
    const url = `${API_BASE_URL}/api/test?name=${encodeURIComponent(name)}`;

    try {
        const response = await fetch(url);
        const data = await response.json();
        document.getElementById('output').innerText =
            `Code: ${response.status} | Status: ${data.status} | Message: ${data.message}`;
        writeLog('debugConsole', `GET ${url} [${response.status}]`, data);
    } catch (error) {
        document.getElementById('output').innerText = 'Failed to connect with the API server.';
        writeLog('debugConsole', `GET ${url} [FAILED]`, error.message);
    }
}

// ---------- POKOJE ----------

async function fetchAvailableRooms() {
    const checkIn = document.getElementById('availCheckIn').value;
    const checkOut = document.getElementById('availCheckOut').value;

    const params = new URLSearchParams();
    if (checkIn) params.append('check_in', checkIn);
    if (checkOut) params.append('check_out', checkOut);

    const queryString = params.toString();
    const url = `${API_BASE_URL}/api/rooms/available${queryString ? `?${queryString}` : ''}`;

    try {
        const response = await fetch(url);
        const data = await response.json();
        writeLog('debugConsoleRooms', `GET ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsoleRooms', `GET ${url} [FAILED]`, error.message);
    }
}

async function fetchRoomStatus() {
    const roomNumber = document.getElementById('statusRoomNumber').value;

    if (!roomNumber) {
        alert('Please enter a room number to check status');
        return;
    }

    const url = `${API_BASE_URL}/api/rooms/${encodeURIComponent(roomNumber)}/status`;

    try {
        const response = await fetch(url);
        const data = await response.json();
        writeLog('debugConsoleRooms', `GET ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsoleRooms', `GET ${url} [FAILED]`, error.message);
    }
}

async function fetchAllRooms() {
    const url = `${API_BASE_URL}/api/rooms`;
    try {
        const response = await fetch(url);
        const data = await response.json();
        writeLog('debugConsoleRooms', `GET ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsoleRooms', `GET ${url} [FAILED]`, error.message);
    }
}

async function addRoom() {
    const roomNumber = document.getElementById('roomNumberInput').value;
    const price = document.getElementById('roomPriceInput').value;
    const url = `${API_BASE_URL}/api/room-create`;

    if (!roomNumber || price === '') {
        alert('Please provide room number and price per night');
        return;
    }

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({
                room_number: parseInt(roomNumber, 10),
                price_per_night: parseFloat(price)
            })
        });
        const data = await response.json();
        writeLog('debugConsoleRooms', `POST ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsoleRooms', `POST ${url} [FAILED]`, error.message);
    }
}

async function deleteRoom() {
    const roomNumber = document.getElementById('delRoomNumberOnly').value;
    const url = `${API_BASE_URL}/api/room-destroy`;

    if (!roomNumber) {
        alert('Please enter a room number to delete');
        return;
    }

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({ room_number: parseInt(roomNumber, 10) })
        });
        const data = await response.json();
        writeLog('debugConsoleRooms', `POST ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsoleRooms', `POST ${url} [FAILED]`, error.message);
    }
}

// ---------- REZERWACJE ----------

async function fetchAllReservations() {
    const room = document.getElementById('filterRoom').value.trim();
    const name = document.getElementById('filterName').value.trim();

    const params = new URLSearchParams();
    if (room) params.append('room', room);
    if (name) params.append('name', name);

    const queryString = params.toString();
    const url = `${API_BASE_URL}/api/reservations${queryString ? `?${queryString}` : ''}`;

    try {
        const response = await fetch(url, { headers: getAuthHeaders() });
        const data = await response.json();
        writeLog('debugConsole', `GET ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsole', `GET ${url} [FAILED]`, error.message);
    }
}

async function addReservation() {
    const roomNumber = document.getElementById('addRoomNumber').value;
    const guestName = document.getElementById('addGuestName').value;
    const checkIn = document.getElementById('addCheckIn').value;
    const checkOut = document.getElementById('addCheckOut').value;
    const url = `${API_BASE_URL}/api/reservation-create`;

    if (!roomNumber || !guestName || !checkIn || !checkOut) {
        alert('Please provide room number, guest name, check-in, and check-out');
        return;
    }

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({
                room_number: parseInt(roomNumber, 10),
                guest_name: guestName,
                check_in: checkIn,
                check_out: checkOut
            })
        });
        const data = await response.json();
        writeLog('debugConsole', `POST ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsole', `POST ${url} [FAILED]`, error.message);
    }
}

async function deleteReservation() {
    const reservationId = document.getElementById('delReservationId').value;
    const url = `${API_BASE_URL}/api/reservation-destroy`;

    if (!reservationId) {
        alert('Please enter a reservation ID to delete');
        return;
    }

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({ id: parseInt(reservationId, 10) })
        });
        const data = await response.json();
        writeLog('debugConsole', `POST ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsole', `POST ${url} [FAILED]`, error.message);
    }
}

async function deleteReservationByRoom() {
    const roomNumber = document.getElementById('delRoomNumber').value;
    const url = `${API_BASE_URL}/api/reservation-destroy`;

    if (!roomNumber) {
        alert('Please enter a room number to delete');
        return;
    }

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({ room_number: parseInt(roomNumber, 10) })
        });
        const data = await response.json();
        writeLog('debugConsole', `POST ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsole', `POST ${url} [FAILED]`, error.message);
    }
}

// ---------- KONTA I AUTORYZACJA ----------

function validateLoginPassword(login, password) {
    if(login.length < MIN_LOGIN_LENGTH || login.length > MAX_LOGIN_LENGTH) {
        return `Login must be between ${MIN_LOGIN_LENGTH} and ${MAX_LOGIN_LENGTH} in length`;
    }
    if(SPECIAL_CHARACTERS_REGEX.test(login)) {
        return `Login must not contain special characters`;
    }
    if(password.length < MIN_PASSWORD_LENGTH || password.length > MAX_PASSWORD_LENGTH) {
        return `Password must be between ${MIN_PASSWORD_LENGTH} and ${MAX_PASSWORD_LENGTH} in length`;
    }
    const digits = password.match(/\d/g) || [];
    if(digits.length < 2) {
        return `Password must contain at least 2 digits`;
    }
    if(!/[A-Z]/.test(password)) {
        return `Password must contain at least 1 uppercase letter`;
    }
    if(!SPECIAL_CHARACTERS_REGEX.test(password)) {
        return `Password must contain at least 1 special character`;
    }
    return null;

}

async function fetchAllAccounts() {
    const url = `${API_BASE_URL}/api/users`;
    try {
        const response = await fetch(url, { headers: getAuthHeaders() });
        const data = await response.json();
        writeLog('debugConsoleUsers', `GET ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsoleUsers', `GET ${url} [FAILED]`, error.message);
    }
}

async function addAccount() {
    const _id = document.getElementById('addId').value;
    const _login = document.getElementById('addLogin').value;
    const _password = document.getElementById('addPassword').value;
    const _isAdmin = document.getElementById('addIsAdmin').checked;
    const url = `${API_BASE_URL}/api/user-create`;

    if (!_id || !_login || !_password) {
        alert('Please provide id, login and password');
        return;
    }

    const validationError = validateLoginPassword(_login, _password);
    if (validationError) {
        alert(validationError);
        return;
    }

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({
                id: parseInt(_id, 10),
                acc_login: _login,
                acc_password: _password,
                is_admin: _isAdmin
            })
        });
        const data = await response.json();
        writeLog('debugConsoleUsers', `POST ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsoleUsers', `POST ${url} [FAILED]`, error.message);
    }
}

async function deleteAccount() {
    const _id = document.getElementById('delId').value;
    const url = `${API_BASE_URL}/api/user-destroy`;

    if (!_id) {
        alert('Please provide id');
        return;
    }

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({ id: parseInt(_id, 10) })
        });
        const data = await response.json();
        writeLog('debugConsoleUsers', `POST ${url} [${response.status}]`, data);
    } catch (error) {
        writeLog('debugConsoleUsers', `POST ${url} [FAILED]`, error.message);
    }
}

async function loginAccount() {
    const _login = document.getElementById('loginName').value;
    const _password = document.getElementById('loginPassword').value;
    const url = `${API_BASE_URL}/api/user-login`;

    if (!_login || !_password) {
        alert('Please provide login and password');
        return;
    }

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                acc_login: _login,
                acc_password: _password
            })
        });
        const data = await response.json();
        writeLog('debugConsoleUsers', `POST ${url} [${response.status}]`, data);

        if (data.status === 'success' && data.data) {
            authToken = data.data.token;
            document.getElementById('currentUser').innerText = data.data.login;
            document.getElementById('currentAdmin').innerText = data.data.is_admin ? 'Yes' : 'No';
            document.getElementById('currentToken').innerText = `${authToken.slice(0, 12)}...`;
        }
    } catch (error) {
        writeLog('debugConsoleUsers', `POST ${url} [FAILED]`, error.message);
    }
}

async function logoutAccount() {
    const url = `${API_BASE_URL}/api/user-logout`;

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: getAuthHeaders()
        });
        const data = await response.json();
        writeLog('debugConsoleUsers', `POST ${url} [${response.status}]`, data);

        if (data.status === 'success') {
            authToken = null;
            document.getElementById('currentUser').innerText = 'None';
            document.getElementById('currentAdmin').innerText = 'No';
            document.getElementById('currentToken').innerText = 'None';
            document.getElementById('loginName').value = '';
            document.getElementById('loginPassword').value = '';
        }
    } catch (error) {
        writeLog('debugConsoleUsers', `POST ${url} [FAILED]`, error.message);
    }
}
