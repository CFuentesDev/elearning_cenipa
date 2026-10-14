odoo.define('custom_quiz_elearning.quiz_behavior', function (require) {
    'use strict';

    var ajax = require('web.ajax');

    function procesarExamenReal(slideId) {
        var $quizContainer = $('.o_wslides_js_lesson_quiz');
        
        if ($quizContainer.data('is-retrying')) {
            return;
        }

        ajax.jsonRpc('/custom_quiz/get_last_answers', 'call', {
            'slide_id': slideId
        }).then(function (result) {
            if (result && result.answers && result.answers.length > 0) {
                
                // 1. Limpiamos la basura de Odoo
                $('.o_wslides_quiz_answer').removeClass('list-group-item-success list-group-item-danger').css({'background-color': '', 'color': ''});
                $('.o_wslides_quiz_answer i.fa-check-circle, .o_wslides_quiz_answer i.fa-times-circle').addClass('d-none');
                $('.o_wslides_quiz_answer i.fa-circle').removeClass('d-none');
                $('.alert-danger, .alert-warning').hide(); 

                // BLOQUEO DE SEGURIDAD: Desactivamos los radios para que no modifiquen el intento viejo
                $('input[type="radio"]').prop('disabled', true);

                // 2. Pintamos el intento real
                result.answers.forEach(function(ans) {
                    var $answerEl = $('a[data-answer-id="' + ans.answer_id + '"]');
                    $answerEl.find('i.fa-circle').addClass('d-none');
                    
                    if (ans.is_correct) {
                        $answerEl.addClass('list-group-item-success');
                        $answerEl.find('i.fa-check-circle').removeClass('d-none');
                        // Marcamos el radio button visualmente
                        $answerEl.find('input[type="radio"]').prop('checked', true);
                    } else {
                        $answerEl.addClass('list-group-item-danger');
                        $answerEl.css({'background-color': '#f8d7da', 'color': '#721c24'});
                        $answerEl.find('i.fa-times-circle').removeClass('d-none');
                        $answerEl.find('input[type="radio"]').prop('checked', true);
                    }
                });

                // 2.5 ACTUALIZAMOS EL XML DINÁMICAMENTE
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
                // 3. FLUJO DE NOTA Y BOTONES DE DECISIÓN
                // ====================================================================
                $('.custom_grade_container').remove(); 

                if (result.grade >= 0 || attempts > 0) {
                    var tituloNota = result.is_completed ? 'Calificación Definitiva' : 'Calificación Parcial';
                    var bgClass = result.is_completed ? '#f8f9fa' : '#ffffff';
                    
                    var gradeHtml = '<div class="custom_grade_container alert border text-center shadow-sm mb-4 w-100" style="background-color: '+bgClass+'; border-left: 5px solid #17a2b8 !important;">' +
                                    '<h4 class="m-0"><i class="fa fa-graduation-cap text-info mr-2"></i> ' + tituloNota + ': <strong class="text-dark">' + result.grade + ' / 20</strong></h4>';
                    
                    if (!result.is_completed && attempts < 3) {
                        gradeHtml += '<hr>' +
                                     '<p class="mb-3 text-dark">Aún te quedan intentos. ¿Estás conforme con esta calificación o deseas intentar de nuevo para mejorarla?</p>' +
                                     '<div class="d-flex justify-content-center flex-wrap">' +
                                        '<button id="btn_accept_grade" class="btn btn-success px-4 py-2 m-1 shadow-sm font-weight-bold"><i class="fa fa-check-circle mr-1"></i> Estoy conforme, finalizar Quiz</button>' +
                                        '<button id="btn_retry_quiz" class="btn btn-outline-primary px-4 py-2 m-1 shadow-sm font-weight-bold"><i class="fa fa-refresh mr-1"></i> Volver a intentar</button>' +
                                     '</div>' +
                                     '<small class="text-muted d-block mt-3"><i class="fa fa-info-circle"></i> Recuerda: en el segundo intento, tu nota máxima posible será 17, mientras que en el tercer intento será de 15.</small>';
                    } else {
                        gradeHtml += '<small class="text-muted mt-2 d-block">Has completado este contenido y tu nota ha sido guardada.</small>';
                    }
                    
                    gradeHtml += '</div>';
                    
                    var $lastAnswerList = $('.o_wslides_quiz_answer').last().closest('.list-group');
                    
                    if ($lastAnswerList.length > 0) {
                        $lastAnswerList.parent().after(gradeHtml);
                    } else {
                        $quizContainer.append(gradeHtml);
                    }

                    // --- ACCIÓN BOTÓN 1: Finalizar ---
                    $('#btn_accept_grade').off('click').on('click', function() {
                        var $btn = $(this);
                        $btn.prop('disabled', true).html('<i class="fa fa-spinner fa-spin mr-1"></i> Guardando...');
                        
                        ajax.jsonRpc('/custom_quiz/accept_grade', 'call', {
                            'slide_id': slideId
                        }).then(function (res) {
                            if(res.success) {
                                window.location.reload(); 
                            }
                        });
                    });

                    // --- ACCIÓN BOTÓN 2: Volver a Intentar ---
                    $('#btn_retry_quiz').off('click').on('click', function() {
                        var $btn = $(this);
                        $btn.prop('disabled', true).html('<i class="fa fa-spinner fa-spin mr-1"></i> Preparando nuevo intento...');
                        
                        // Dejamos una nota en la memoria de que esto fue intencional
                        sessionStorage.setItem('custom_retry_slide_' + slideId, 'true');
                        
                        window.location.reload();
                    });
                }
            }
        });
    }

    // Prevención de envíos múltiples simultáneos (doble clic)
    $(document).on('click', '.o_wslides_js_lesson_quiz_submit', function (e) {
        var $btn = $(this);
        if ($btn.data('is_submitting')) {
            e.preventDefault();
            e.stopImmediatePropagation();
            return false;
        }
        $btn.data('is_submitting', true);
        setTimeout(function () {
            $btn.data('is_submitting', false);
        }, 6000);
    });

    $(document).ajaxComplete(function(event, xhr, settings) {
        if (settings.url && settings.url.indexOf('/slides/slide/quiz/submit') !== -1) {
            $('.o_wslides_js_lesson_quiz_submit').data('is_submitting', false);
            var $quizContainer = $('.o_wslides_js_lesson_quiz');
            $quizContainer.data('is-retrying', false);

            var resultJson = xhr.responseJSON && xhr.responseJSON.result;
            if (resultJson) {
                var slideId = $quizContainer.data('id') || parseInt((window.location.pathname.match(/-(\d+)(?!.*\d)/) || [])[1]);

                setTimeout(function() {
                    if (slideId) procesarExamenReal(slideId);
                }, 500);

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

    setInterval(function() {
        if ($('.o_wslides_js_lesson_quiz').data('is-retrying')) return;

        var hayVerdes = $('.o_wslides_quiz_answer.list-group-item-success').length > 0;
        var hayRojas = $('.o_wslides_quiz_answer.list-group-item-danger').length > 0;
        var hayAlertas = $('.alert-danger:visible').length > 0;

        if (hayVerdes || hayRojas || hayAlertas) {
            var url = window.location.pathname;
            if ($('body').data('recolored') !== url) {
                $('body').data('recolored', url);
                
                var slideId = $('.o_wslides_js_lesson_quiz').data('id') || parseInt((url.match(/-(\d+)(?!.*\d)/) || [])[1]);
                if (slideId) procesarExamenReal(slideId);
            }
        }
    }, 1000); 

    // ====================================================================
    // ESCUDO ANTI-RECARGAS Y HACKS DE DISEÑO (AL CARGAR LA PÁGINA)
    // ====================================================================
    $(document).ready(function () {
        
        // 1. Ocultar botón de Reiniciar nativo
        $('<style>.o_wslides_js_lesson_quiz_reset { display: none !important; }</style>').appendTo('head');

        // 2. RECUPERACIÓN DE ESTADO: Verificamos si el usuario recargó la página
        var slideIdStr = window.location.pathname.match(/-(\d+)(?!.*\d)/);
        var slideIdOnLoad = $('.o_wslides_js_lesson_quiz').data('id') || (slideIdStr ? parseInt(slideIdStr[1]) : null);
        
        if (slideIdOnLoad) {
            var isIntentionalRetry = sessionStorage.getItem('custom_retry_slide_' + slideIdOnLoad);
            
            if (isIntentionalRetry === 'true') {
                sessionStorage.removeItem('custom_retry_slide_' + slideIdOnLoad);
            } else {
                setTimeout(function() {
                    procesarExamenReal(slideIdOnLoad);
                }, 2000);
            }
        }

        // 3. MOVER PESTAÑAS (Comentarios, Sobre, etc.)
        var cazadorDeComentarios = setInterval(function() {
            var $pestanas = $('.nav.nav-tabs'); 
            var $quiz = $('.o_wslides_js_lesson_quiz'); 
            
            if ($pestanas.length > 0 && $quiz.length > 0) {
                clearInterval(cazadorDeComentarios); 
                
                var $bloqueCompletoPestanas = $pestanas.parent();
                if ($bloqueCompletoPestanas.find('.tab-content').length === 0) {
                    $bloqueCompletoPestanas = $pestanas.parent().parent();
                }

                var $muroContenedor = $('<div class="w-100 clearfix" style="clear: both; display: block; height: 30px;"></div>');
                
                $quiz.css({'width': '100%', 'display': 'block'});

                $quiz.after($muroContenedor);
                $muroContenedor.after($bloqueCompletoPestanas);
            }
        }, 50);
        
        setTimeout(function() { clearInterval(cazadorDeComentarios); }, 3000);
    });
});
// ULTIMA VERSION BUENA