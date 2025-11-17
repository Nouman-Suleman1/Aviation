const PING_URL = '/ping'
const LOGIN_URL = '/';
const options = { 
    intervalMinutes: 1,
    isPolling: false 
};

function startPolling(intervalMinutes) {
    setTimeout(fetchExpire, 1000 * 60 * options.intervalMinutes)
};

function fetchExpire() {
    $.ajax({
        url: PING_URL
    }).done( function(response) {
        options.isPolling = response.is_logged_in
        if (response.session_expiry) {
            window.location.replace(LOGIN_URL)
        } else {
            startPolling(options.intervalMinutes);
        }
    })
};

function fetchSessionData() {
    $.ajax({ url: PING_URL })
        .done(function (response) {
            options.isPolling = response.is_logged_in
            if (options.isPolling) {
                startPolling(options.intervalMinutes);
            }
        });
};

$(document).ready(function () {
    fetchSessionData();
});