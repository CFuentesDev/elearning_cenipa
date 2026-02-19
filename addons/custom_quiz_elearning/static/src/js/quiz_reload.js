odoo.define('custom_quiz_elearning.quiz_reload', function (require) {
    'use strict';

    var publicWidget = require('web.public.widget');
    
    // Nos aseguramos de que el módulo original de Odoo cargue primero
    require('website_slides.course.quiz');

    // Si por alguna razón no existe el widget en esta página, detenemos la ejecución
    if (!publicWidget.registry.websiteSlidesQuiz) {
        return;
    }

    // Inyectamos nuestra modificación en el widget oficial
    publicWidget.registry.websiteSlidesQuiz.include({
        
        async _submitQuiz() {
            // 1. Ejecutamos el envío de respuestas normal de Odoo
            await this._super.apply(this, arguments);

            // 2. Verificamos si la lección acaba de ser completada (aprobó o llegó al límite)
            if (this.slide && this.slide.completed) {
                
                // 3. Descongelamos la pantalla eliminando las clases del modal invisible
                $('body').removeClass('modal-open');
                $('.modal-backdrop').remove();
                
                // 4. Recargamos la página automáticamente
                window.location.reload(true);
            }
        }
    });
});