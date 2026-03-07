odoo.define('custom_quiz_elearning.quiz_behavior', function (require) {
    'use strict';

    var ajax = require('web.ajax');

    // ====================================================================
    // FUNCIÓN ÚNICA: Repinta colores y pone Nota (Garantizado en Fullscreen)
    // ====================================================================
    function procesarExamenReal(slideId) {
        ajax.jsonRpc('/custom_quiz/get_last_answers', 'call', {
            'slide_id': slideId
        }).then(function (result) {
            if (result && result.answers && result.answers.length > 0) {
                
                // 1. Limpiamos la basura de Odoo
                $('.o_wslides_quiz_answer').removeClass('list-group-item-success list-group-item-danger').css({'background-color': '', 'color': ''});
                $('.o_wslides_quiz_answer i.fa-check-circle, .o_wslides_quiz_answer i.fa-times-circle').addClass('d-none');
                $('.o_wslides_quiz_answer i.fa-circle').removeClass('d-none');
                $('.alert-danger, .alert-warning').hide(); 

                // 2. Pintamos el intento real (Verde y Rojo)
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

                // ====================================================================
                // 2.5 NUEVO: ACTUALIZAMOS EL XML DINÁMICAMENTE CON LA DATA DE PYTHON
                // ====================================================================
                var attempts = result.attempts_count || 0;
                var $tracker = $('.custom_attempt_tracker');
                
                if ($tracker.length > 0) {
                    if (attempts === 0) {
                        $tracker.attr('class', 'badge badge-success p-2 custom_attempt_tracker').text('Intento 1 de 3');
                    } else if (attempts === 1) {
                        $tracker.attr('class', 'badge badge-warning p-2 custom_attempt_tracker').text('Intento 2 de 3');
                    } else if (attempts === 2) {
                        $tracker.attr('class', 'badge badge-danger p-2 custom_attempt_tracker').text('Intento 3 de 3 (Último)');
                    } else {
                        $tracker.attr('class', 'badge badge-dark p-2 custom_attempt_tracker').html('<i class="fa fa-lock"></i> Intentos Agotados');
                    }
                }
                // ====================================================================

                // 3. FLUJO DE NOTA DEFINITIVA (Con anclaje para Fullscreen)
                $('.custom_grade_container').remove(); 

                if (result.is_completed && result.grade > 0) {
                    var gradeHtml = '<div class="custom_grade_container alert alert-info text-center shadow-sm mb-4 w-100" style="background-color: #f8f9fa; border-left: 5px solid #17a2b8;">' +
                                    '<h4 class="m-0"><i class="fa fa-graduation-cap text-info mr-2"></i> Calificación Obtenida: <strong class="text-dark">' + result.grade + ' / 20</strong></h4>' +
                                    '<small class="text-muted">Esta es tu nota definitiva.</small></div>';
                    
                    var $firstAnswerList = $('.o_wslides_quiz_answer').first().closest('.list-group');
                    if ($firstAnswerList.length > 0) {
                        $firstAnswerList.parent().before(gradeHtml);
                    } else {
                        $('.o_wslides_js_lesson_quiz').prepend(gradeHtml);
                    }
                }
            }
        });
    }

    // ====================================================================
    // 1. INTERCEPTAR EL ENVÍO 
    // ====================================================================
    $(document).ajaxComplete(function(event, xhr, settings) {
        if (settings.url && settings.url.indexOf('/slides/slide/quiz/submit') !== -1) {
            var resultJson = xhr.responseJSON && xhr.responseJSON.result;
            
            if (resultJson) {
                var slideId = $('.o_wslides_js_lesson_quiz').data('id') || parseInt((window.location.pathname.match(/-(\d+)(?!.*\d)/) || [])[1]);

                // B. Repintamos las respuestas reales, la nota Y LA BARRA DE INTENTOS
                setTimeout(function() {
                    if (slideId) procesarExamenReal(slideId);
                }, 500);

                // C. Hackeamos el Modal si el usuario aprobó/terminó
                if (resultJson.completed) {
                    var modalInterval = setInterval(function() {
                        var $modal = $('.modal.show'); 
                        if ($modal.length > 0) {
                            clearInterval(modalInterval);
                            
                            $modal.find('.modal-title').html('<i class="fa fa-check-circle text-success mr-2"></i>¡Evaluación Completada!');
                            $modal.find('.modal-body').html('<div class="text-center py-4"><h4 class="text-dark">¡Excelente trabajo!</h4><p class="text-muted mt-2">Has completado esta evaluación.</p></div>');
                            
                            var $botones = $modal.find('.modal-footer a, .modal-footer button');
                            $botones.each(function() {
                                var txt = $(this).text().trim().toLowerCase();
                                if (txt.indexOf('revisar') !== -1 || txt === 'cerrar') {
                                    $(this).text('Revisar mis respuestas').removeClass('btn-light').addClass('btn-outline-primary');
                                } else if (txt.indexOf('finalizar') !== -1 || txt.indexOf('siguiente') !== -1) {
                                    $(this).text('Siguiente contenido').removeClass('btn-secondary').addClass('btn-primary');
                                }
                            });
                        }
                    }, 100);
                    setTimeout(function() { clearInterval(modalInterval); }, 3000); 
                }
            }
        }
    });

    // ====================================================================
    // 2. EL VIGILANTE (Mantiene todo sincronizado si recargas la página)
    // ====================================================================
    setInterval(function() {
        if ($('.o_wslides_quiz_answer.list-group-item-success').length > 0 || $('.alert-danger:visible').length > 0) {
            var url = window.location.pathname;
            if ($('body').data('recolored') !== url) {
                $('body').data('recolored', url);
                
                var slideId = $('.o_wslides_js_lesson_quiz').data('id') || parseInt((url.match(/-(\d+)(?!.*\d)/) || [])[1]);
                if (slideId) procesarExamenReal(slideId);
            }
        }
    }, 1000); 
});