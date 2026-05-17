/* ============================================
   MG ENTERPRISES - MAIN JAVASCRIPT
   Spring Green Theme
   ============================================ */

// Wait for DOM to load
document.addEventListener('DOMContentLoaded', function() {
    
    // ============================================
    // SIDEBAR TOGGLE FUNCTIONALITY
    // ============================================
    const menuToggle = document.getElementById('menuToggle');
    const sidebar = document.getElementById('sidebar');
    const sidebarClose = document.getElementById('sidebarClose');
    const sidebarOverlay = document.getElementById('sidebarOverlay');
    
    function openSidebar() {
        if (sidebar) {
            sidebar.classList.add('open');
            if (sidebarOverlay) sidebarOverlay.classList.add('active');
            document.body.style.overflow = 'hidden';
        }
    }
    
    function closeSidebar() {
        if (sidebar) {
            sidebar.classList.remove('open');
            if (sidebarOverlay) sidebarOverlay.classList.remove('active');
            document.body.style.overflow = '';
        }
    }
    
    if (menuToggle) {
        menuToggle.addEventListener('click', openSidebar);
    }
    
    if (sidebarClose) {
        sidebarClose.addEventListener('click', closeSidebar);
    }
    
    if (sidebarOverlay) {
        sidebarOverlay.addEventListener('click', closeSidebar);
    }
    
    // Close sidebar on window resize
    window.addEventListener('resize', function() {
        if (window.innerWidth > 1024 && sidebar && sidebar.classList.contains('open')) {
            closeSidebar();
        }
    });
    
    // ============================================
    // PROFILE DROPDOWN
    // ============================================
    const profileInfo = document.getElementById('profileInfo');
    const profileDropdown = document.getElementById('profileDropdown');
    
    if (profileInfo && profileDropdown) {
        profileInfo.addEventListener('click', function(e) {
            e.stopPropagation();
            profileDropdown.classList.toggle('show');
        });
        
        // Close dropdown when clicking outside
        document.addEventListener('click', function(e) {
            if (profileDropdown.classList.contains('show')) {
                if (!profileInfo.contains(e.target) && !profileDropdown.contains(e.target)) {
                    profileDropdown.classList.remove('show');
                }
            }
        });
    }
    
    // ============================================
    // REPORTS SUBMENU
    // ============================================
    const reportsMenu = document.getElementById('reportsMenu');
    if (reportsMenu) {
        reportsMenu.addEventListener('click', function(e) {
            if (!e.target.closest('.submenu-item')) {
                this.classList.toggle('open');
            }
        });
    }
    
    // ============================================
    // AUTO-DISMISS ALERTS
    // ============================================
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        // Auto dismiss after 5 seconds
        setTimeout(() => {
            dismissAlert(alert);
        }, 5000);
        
        // Add close button
        if (!alert.querySelector('.alert-close')) {
            const closeBtn = document.createElement('button');
            closeBtn.innerHTML = '<i class="fas fa-times"></i>';
            closeBtn.className = 'alert-close';
            closeBtn.addEventListener('click', () => dismissAlert(alert));
            alert.style.position = 'relative';
            alert.style.paddingRight = '40px';
            alert.appendChild(closeBtn);
        }
    });
    
    function dismissAlert(alert) {
        alert.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
        alert.style.opacity = '0';
        alert.style.transform = 'translateY(-20px)';
        setTimeout(() => {
            if (alert.parentNode) alert.remove();
        }, 300);
    }
    
    // ============================================
    // HIGHLIGHT CURRENT PAGE
    // ============================================
    const currentLocation = window.location.pathname;
    const navLinks = document.querySelectorAll('.sidebar .nav-item:not(.has-submenu)');
    
    navLinks.forEach(link => {
        const linkPath = link.getAttribute('href');
        if (linkPath && linkPath !== '#' && currentLocation.includes(linkPath)) {
            link.classList.add('active');
        }
    });
    
    // ============================================
    // RIPPLE EFFECT
    // ============================================
    const rippleElements = document.querySelectorAll('.nav-item, .dropdown-item, .menu-toggle, .profile-info');
    
    rippleElements.forEach(element => {
        element.addEventListener('click', function(e) {
            const ripple = document.createElement('span');
            ripple.classList.add('ripple-effect');
            const rect = this.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            ripple.style.width = ripple.style.height = `${size}px`;
            ripple.style.left = `${e.clientX - rect.left - size/2}px`;
            ripple.style.top = `${e.clientY - rect.top - size/2}px`;
            
            this.style.position = 'relative';
            this.style.overflow = 'hidden';
            this.appendChild(ripple);
            
            setTimeout(() => ripple.remove(), 600);
        });
    });
    
    // Add ripple animation
    const style = document.createElement('style');
    style.textContent = `
        @keyframes ripple {
            from {
                transform: scale(0);
                opacity: 1;
            }
            to {
                transform: scale(4);
                opacity: 0;
            }
        }
        .ripple-effect {
            position: absolute;
            background: rgba(255,255,255,0.4);
            border-radius: 50%;
            pointer-events: none;
            animation: ripple 0.6s linear;
        }
    `;
    document.head.appendChild(style);
    
    // ============================================
    // PREVENT BODY SCROLL WHEN SIDEBAR OPEN
    // ============================================
    if (sidebar) {
        sidebar.addEventListener('touchmove', function(e) {
            if (sidebar.classList.contains('open')) {
                e.stopPropagation();
            }
        });
    }
    
    // ============================================
    // SMOOTH SCROLL FOR ANCHOR LINKS
    // ============================================
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const href = this.getAttribute('href');
            if (href !== '#' && href !== '') {
                e.preventDefault();
                const target = document.querySelector(href);
                if (target) {
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            }
        });
    });
    
    // ============================================
    // ADD TOOLTIPS (Optional)
    // ============================================
    const tooltipElements = document.querySelectorAll('[data-tooltip]');
    tooltipElements.forEach(element => {
        element.addEventListener('mouseenter', (e) => {
            const tooltipText = element.getAttribute('data-tooltip');
            const tooltip = document.createElement('div');
            tooltip.className = 'custom-tooltip';
            tooltip.textContent = tooltipText;
            tooltip.style.cssText = `
                position: absolute;
                background: rgba(0,0,0,0.8);
                color: white;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 12px;
                pointer-events: none;
                z-index: 10000;
                white-space: nowrap;
            `;
            
            const rect = element.getBoundingClientRect();
            tooltip.style.left = `${rect.left + rect.width/2}px`;
            tooltip.style.top = `${rect.top - 30}px`;
            tooltip.style.transform = 'translateX(-50%)';
            
            document.body.appendChild(tooltip);
            
            element.addEventListener('mouseleave', () => tooltip.remove(), { once: true });
        });
    });
});

// ============================================
// CLICK OUTSIDE HANDLER FOR MOBILE SIDEBAR
// ============================================
document.addEventListener('click', function(event) {
    const sidebar = document.getElementById('sidebar');
    const menuToggle = document.getElementById('menuToggle');
    
    if (sidebar && sidebar.classList.contains('open')) {
        if (!sidebar.contains(event.target) && !menuToggle.contains(event.target)) {
            const sidebarOverlay = document.getElementById('sidebarOverlay');
            sidebar.classList.remove('open');
            if (sidebarOverlay) sidebarOverlay.classList.remove('active');
            document.body.style.overflow = '';
        }
    }
});