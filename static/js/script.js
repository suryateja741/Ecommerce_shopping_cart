document.addEventListener('DOMContentLoaded', function() {
    // 1. Auto-dismiss Flash Messages
    const flashAlerts = document.querySelectorAll('.alert-dismissible');
    flashAlerts.forEach(function(alert) {
        setTimeout(function() {
            // Smoothly fade out using bootstrap utility classes or standard JS
            alert.classList.add('fade');
            setTimeout(function() {
                alert.remove();
            }, 300);
        }, 5000);
    });

    // 2. Quantity Selector Interactions in Cart
    const quantitySelectors = document.querySelectorAll('.qty-selector');
    quantitySelectors.forEach(function(selector) {
        const minusBtn = selector.querySelector('.qty-btn-minus');
        const plusBtn = selector.querySelector('.qty-btn-plus');
        const input = selector.querySelector('.qty-input');
        const maxStock = parseInt(input.getAttribute('max')) || 999;
        
        minusBtn.addEventListener('click', function() {
            let currentVal = parseInt(input.value) || 1;
            if (currentVal > 1) {
                input.value = currentVal - 1;
                // Automatically submit parent form if in cart
                if (selector.closest('form')) {
                    selector.closest('form').submit();
                }
            }
        });

        plusBtn.addEventListener('click', function() {
            let currentVal = parseInt(input.value) || 1;
            if (currentVal < maxStock) {
                input.value = currentVal + 1;
                // Automatically submit parent form if in cart
                if (selector.closest('form')) {
                    selector.closest('form').submit();
                }
            } else {
                alert('Cannot select more than available stock limit: ' + maxStock);
            }
        });
    });

    // 3. Product Image Upload Preview
    const imageUploadInput = document.getElementById('image-upload-input');
    const imagePreviewContainer = document.getElementById('image-preview-container');
    const imagePreview = document.getElementById('image-preview');

    if (imageUploadInput && imagePreviewContainer && imagePreview) {
        imageUploadInput.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const reader = new FileReader();
                reader.addEventListener('load', function() {
                    imagePreview.setAttribute('src', this.result);
                    imagePreviewContainer.classList.remove('d-none');
                });
                reader.readAsDataURL(file);
            } else {
                imagePreviewContainer.classList.add('d-none');
                imagePreview.setAttribute('src', '');
            }
        });
    }

    // 4. Loading Spinner on Form Submissions
    const spinnerForms = document.querySelectorAll('.needs-spinner');
    const spinnerOverlay = document.getElementById('loading-spinner-overlay');
    
    spinnerForms.forEach(function(form) {
        form.addEventListener('submit', function() {
            if (spinnerOverlay) {
                spinnerOverlay.classList.remove('d-none');
                spinnerOverlay.style.display = 'flex';
            }
        });
    });
});
