/* MedVision AI — Frontend Helpers */

// Show spinner overlay when diagnosis is being triggered
document.addEventListener('DOMContentLoaded', function () {

    // Spinner on diagnosis form submit
    document.querySelectorAll('form[action*="run/"]').forEach(function (form) {
        form.addEventListener('submit', function () {
            showSpinner('Running AI diagnosis… this may take 30–60 seconds.');
        });
    });

    // Spinner on heatmap form submit
    document.querySelectorAll('form[action*="heatmap/"]').forEach(function (form) {
        form.addEventListener('submit', function () {
            showSpinner('Generating attention heatmap…');
        });
    });

    // Image file preview
    var fileInput = document.querySelector('input[type="file"]');
    if (fileInput) {
        fileInput.addEventListener('change', function (e) {
            var file = e.target.files[0];
            if (file && file.type.startsWith('image/')) {
                var reader = new FileReader();
                reader.onload = function (ev) {
                    var preview = document.getElementById('preview-img');
                    var container = document.getElementById('preview-container');
                    if (preview && container) {
                        preview.src = ev.target.result;
                        container.style.display = 'block';
                    }
                };
                reader.readAsDataURL(file);
            }
        });
    }

    // Auto-dismiss alerts after 4 seconds
    document.querySelectorAll('.alert.alert-success').forEach(function (alert) {
        setTimeout(function () {
            var bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 4000);
    });
});

function showSpinner(message) {
    var overlay = document.createElement('div');
    overlay.className = 'spinner-overlay';
    overlay.innerHTML =
        '<div class="box">' +
        '<div class="spinner-border text-primary mb-3" role="status"></div>' +
        '<div class="fw-semibold">' + (message || 'Processing…') + '</div>' +
        '<div class="text-muted small mt-1">Please do not close this page.</div>' +
        '</div>';
    document.body.appendChild(overlay);
}
