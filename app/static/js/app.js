/* GeraltShop - Client-Side JavaScript */

document.addEventListener('DOMContentLoaded', function() {
    // Auto-dismiss flash messages
    setTimeout(function() {
        document.querySelectorAll('.flash').forEach(function(el) {
            el.style.opacity = '0';
            el.style.transition = 'opacity 0.5s';
            setTimeout(function() { el.remove(); }, 500);
        });
    }, 5000);

    var hash = window.location.hash.substring(1);
    if (hash) {
        var welcomeDiv = document.getElementById('welcome-message');
        if (welcomeDiv) {
            welcomeDiv.innerHTML = 'Welcome back, ' + decodeURIComponent(hash) + '!';
        }
    }

    var urlParams = new URLSearchParams(window.location.search);
    var ref = urlParams.get('ref');
    if (ref) {
        var refDiv = document.getElementById('referral-banner');
        if (refDiv) {
            refDiv.innerHTML = '<div class="flash flash-info">Referred by: ' + ref + '</div>';
        }
    }

    // Product image placeholder icons based on category
    var categoryIcons = {
        'swords': '\u2694',
        'potions': '\u2697',
        'armor': '\u{1F6E1}',
        'materials': '\u2B50',
        'books': '\u{1F4D6}',
        'gwent': '\u{1F0CF}'
    };

    document.querySelectorAll('.card-img').forEach(function(img) {
        var category = img.getAttribute('data-category');
        if (category && categoryIcons[category]) {
            img.textContent = categoryIcons[category];
        }
    });

    // Star rating widget
    document.querySelectorAll('.star-rating').forEach(function(widget) {
        var stars = widget.querySelectorAll('.star');
        var input = widget.querySelector('input[name="rating"]');

        stars.forEach(function(star, index) {
            star.addEventListener('click', function() {
                input.value = index + 1;
                stars.forEach(function(s, i) {
                    s.classList.toggle('active', i <= index);
                });
            });

            star.addEventListener('mouseenter', function() {
                stars.forEach(function(s, i) {
                    s.style.color = i <= index ? '#e8c86e' : '#5a5855';
                });
            });
        });

        widget.addEventListener('mouseleave', function() {
            var val = parseInt(input.value) || 0;
            stars.forEach(function(s, i) {
                s.style.color = i < val ? '#e8c86e' : '#5a5855';
            });
        });
    });

    // Quantity controls
    document.querySelectorAll('.qty-btn').forEach(function(btn) {
        btn.addEventListener('click', function() {
            var input = this.parentElement.querySelector('input[name="quantity"]');
            var val = parseInt(input.value) || 1;
            if (this.classList.contains('qty-plus')) {
                input.value = val + 1;
            } else if (this.classList.contains('qty-minus') && val > 1) {
                input.value = val - 1;
            }
        });
    });
});

function getUserInfo() {
    var cookies = document.cookie.split(';');
    var info = {};
    cookies.forEach(function(c) {
        var parts = c.trim().split('=');
        info[parts[0]] = parts[1];
    });
    return info;
}

// Cart export function
function exportCart() {
    fetch('/cart/export')
        .then(function(r) { return r.json(); })
        .then(function(data) {
            var el = document.createElement('textarea');
            el.value = data.cart_backup;
            document.body.appendChild(el);
            el.select();
            document.execCommand('copy');
            document.body.removeChild(el);
            alert('Cart backup copied to clipboard!');
        });
}
