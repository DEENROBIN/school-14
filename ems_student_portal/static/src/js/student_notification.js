odoo.define('ems_student_portal.student_notification', function (require) {
    "use strict";

    const ajax = require('web.ajax');

    console.log("✅ Student notification system loaded");

    function getRedirectUrl(note) {
        if (note.type === 'announcement') return `/student/announcements/${note.record_id}`;
        if (note.type === 'assignment') return `/student/assignments/${note.record_id}`;
        if (note.type === 'event') return `/student/events/${note.record_id}`;
        if (note.type === 'routine') return `/student/timetable`;
        if (note.type === 'material') return `/student/materials/${note.record_id}`;
        if (note.type === 'pre_evaluation') return `/student/pre-evaluations/${note.record_id}`;
        return '/student/portal';
    }

    function showToast(note) {
        const seenKey = `student_notif_seen_${note.id}`;

        // 🚫 Firefox FIX: prevent duplicate popup
        if (sessionStorage.getItem(seenKey)) {
            return;
        }
        sessionStorage.setItem(seenKey, '1');

        const toast = document.createElement('div');
        toast.className = 'student-toast';
        toast.innerHTML = `
            <div class="toast-title">🔔 New Notification</div>
            <div class="toast-body">${note.title}</div>
        `;

        toast.onclick = function () {
            ajax.jsonRpc('/student/notifications/mark_read', 'call', {
                note_id: note.id
            }).then(() => {
                sessionStorage.removeItem(seenKey); // cleanup
                window.location.href = getRedirectUrl(note);
            });
        };

        document.body.appendChild(toast);

        setTimeout(() => toast.classList.add('show'), 100);
        setTimeout(() => toast.remove(), 8000);
    }

    function checkNotifications() {
        ajax.jsonRpc('/student/notifications/unread', 'call', {}, {
            headers: {
                'Cache-Control': 'no-store',
                'Pragma': 'no-cache'
            }
        }).then(function (data) {
            if (!data || !data.length) return;

            // Badge update
            const badge = document.querySelector('#student_notification_badge');
            if (badge) {
                if (data.length > 0) {
                    badge.innerText = data.length;
                    badge.classList.remove('d-none');
                } else {
                    badge.classList.add('d-none');
                }
            }


            data.forEach(showToast);
        });
    }

    // 🔁 Run once on load
    checkNotifications();

    // 🔁 Poll every 30 seconds
    const notifTimer = setInterval(checkNotifications, 30000);

    // 🚫 Firefox FIX: stop timer on navigation
    window.addEventListener('beforeunload', function () {
        clearInterval(notifTimer);
    });
});
