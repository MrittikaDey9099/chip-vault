// static/js/slider.js
document.addEventListener('DOMContentLoaded', function() {
    // Initialize carousel with custom settings
    const featuredSlider = document.getElementById('featuredSlider');
    if (featuredSlider) {
        const carousel = new bootstrap.Carousel(featuredSlider, {
            interval: 5000, // 5 seconds
            wrap: true,
            touch: true
        });
        
        // Add keyboard navigation
        document.addEventListener('keydown', function(e) {
            if (e.key === 'ArrowLeft') {
                carousel.prev();
            } else if (e.key === 'ArrowRight') {
                carousel.next();
            }
        });
        
        // Pause on hover
        featuredSlider.addEventListener('mouseenter', function() {
            carousel.pause();
        });
        
        featuredSlider.addEventListener('mouseleave', function() {
            carousel.cycle();
        });
        
        // Update custom dots
        featuredSlider.addEventListener('slide.bs.carousel', function(event) {
            const activeIndex = event.to;
            const dots = document.querySelectorAll('.slider-dot');
            dots.forEach((dot, index) => {
                if (index === activeIndex) {
                    dot.classList.add('active');
                } else {
                    dot.classList.remove('active');
                }
            });
        });
        
        // Custom dot click handlers
        document.querySelectorAll('.slider-dot').forEach((dot, index) => {
            dot.addEventListener('click', function() {
                carousel.to(index);
            });
        });
    }
    
    // Add to cart with HTMX
    document.addEventListener('htmx:afterSwap', function(event) {
        if (event.detail.target.id === 'cart-count') {
            // Show notification
            showNotification('Product added to cart!', 'success');
        }
    });
    
    // Notification function
    function showNotification(message, type) {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'} me-2"></i>
            ${message}
        `;
        
        document.body.appendChild(notification);
        
        // Show notification
        setTimeout(() => {
            notification.classList.add('show');
        }, 10);
        
        // Hide after 3 seconds
        setTimeout(() => {
            notification.classList.remove('show');
            setTimeout(() => {
                notification.remove();
            }, 300);
        }, 3000);
    }
    
    // Add notification styles
    const style = document.createElement('style');
    style.textContent = `
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 1rem 1.5rem;
            border-radius: 8px;
            color: white;
            font-weight: 500;
            z-index: 9999;
            transform: translateX(100%);
            opacity: 0;
            transition: all 0.3s ease;
            max-width: 300px;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.3);
        }
        
        .notification.show {
            transform: translateX(0);
            opacity: 1;
        }
        
        .notification-success {
            background: linear-gradient(45deg, #10b981, #34d399);
            border-left: 4px solid #059669;
        }
        
        .notification-error {
            background: linear-gradient(45deg, #ef4444, #f87171);
            border-left: 4px solid #dc2626;
        }
    `;
    document.head.appendChild(style);
});