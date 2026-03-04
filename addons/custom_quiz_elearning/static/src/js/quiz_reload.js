odoo.define('custom_quiz_elearning.quiz_behavior', function (require) {
    'use strict';

    var ajax = require('web.ajax');

    // 1. RECARGA AL ENVIAR (Para que el botón Siguiente aparezca y no se congele)
    $(document).ajaxComplete(function(event, xhr, settings) {
        if (settings.url && settings.url.indexOf('/slides/slide/quiz/submit') !== -1) {
            if (xhr.responseJSON && xhr.responseJSON.result && xhr.responseJSON.result.completed) {
                $('body').removeClass('modal-open');
                $('.modal-backdrop').remove();
                window.location.reload(true);
            }
        }
    });

    // 2. EL VIGILANTE UNIVERSAL (Funciona en Vista Normal y Fullscreen)
    setInterval(function() {
        // Buscamos si hay alguna respuesta pintada de verde por Odoo
        var $greenAnswers = $('.o_wslides_quiz_answer.list-group-item-success');
        
        if ($greenAnswers.length > 0) {
            var currentUrl = window.location.pathname;
            
            // Usamos la URL como "candado" para no ejecutar esto 1000 veces por segundo
            if ($('body').data('recolored-url') !== currentUrl) {
                $('body').data('recolored-url', currentUrl); // Cerramos el candado
                
                // Extraemos el Slide ID (Si no está en el HTML, lo sacamos de la URL directamente)
                var slideId = $('.o_wslides_js_lesson_quiz').data('id');
                if (!slideId) {
                    var matches = currentUrl.match(/-(\d+)(?!.*\d)/);
                    if (matches) slideId = parseInt(matches[1]);
                }

                if (slideId) {
                    // Llamamos a nuestra ruta fortalecida de Python
                    ajax.jsonRpc('/custom_quiz/get_last_answers', 'call', {
                        'slide_id': slideId
                    }).then(function (result) {
                        
                        if (result && result.answers && result.answers.length > 0) {
                            
                            // A. Borramos los colores falsos de Odoo
                            $('.o_wslides_quiz_answer').removeClass('list-group-item-success list-group-item-danger').css({'background-color': '', 'color': ''});
                            $('.o_wslides_quiz_answer i.fa-check-circle, .o_wslides_quiz_answer i.fa-times-circle').addClass('d-none');
                            $('.o_wslides_quiz_answer i.fa-circle').removeClass('d-none');

                            // B. Pintamos el resultado real (Rojo y Verde)
                            result.answers.forEach(function(ans) {
                                var $answerEl = $('a[data-answer-id="' + ans.answer_id + '"]');
                                $answerEl.find('i.fa-circle').addClass('d-none');
                                
                                if (ans.is_correct) {
                                    $answerEl.addClass('list-group-item-success');
                                    $answerEl.find('i.fa-check-circle').removeClass('d-none');
                                } else {
                                    $answerEl.addClass('list-group-item-danger');
                                    $answerEl.css({'background-color': '#f8d7da', 'color': '#721c24'});
                                    $answerEl.find('i.fa-times-circle').removeClass('d-none');
                                }
                            });

                            // C. INYECTAMOS LA NOTA CON JAVASCRIPT
                            if (result.grade > 0 && $('.custom_grade_container').length === 0) {
                                var gradeHtml = '<div class="custom_grade_container alert alert-info text-center shadow-sm mb-4 w-100" style="background-color: #f8f9fa; border-left: 5px solid #17a2b8;">' +
                                                '<h4 class="m-0"><i class="fa fa-graduation-cap text-info mr-2"></i> Calificación Obtenida: ' +
                                                '<strong class="text-dark">' + result.grade + ' / 20</strong></h4>' +
                                                '<small class="text-muted">Esta es tu nota definitiva.</small></div>';
                                
                                // 1. Encontramos la lista de opciones de la primera pregunta
                                var $firstAnswerList = $('.o_wslides_quiz_answer').first().closest('.list-group');
                                
                                if ($firstAnswerList.length > 0) {
                                    // 2. Subimos al padre (el bloque completo de la pregunta) y ponemos la nota antes de él
                                    $firstAnswerList.parent().before(gradeHtml);
                                } else {
                                    // Plan de contingencia por si la estructura es distinta
                                    $('.o_wslides_js_lesson_quiz').prepend(gradeHtml);
                                }
                            }
                        }
                    }).guardedCatch(function() {
                        $('body').data('recolored-url', null); // Si hay error, abrimos el candado
                    });
                }
            }
        }
    }, 1000); 
});