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

                // 2. Pintamos el intento real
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
                                     '<small class="text-muted d-block mt-3"><i class="fa fa-info-circle"></i> Recuerda: en un nuevo intento, tu nota máxima posible será menor (17 o 15).</small>';
                    } else {
                        gradeHtml += '<small class="text-muted mt-2 d-block">Has completado este contenido y tu nota ha sido guardada.</small>';
                    }
                    
                    gradeHtml += '</div>';
                    
                    var $firstAnswerList = $('.o_wslides_quiz_answer').first().closest('.list-group');
                    if ($firstAnswerList.length > 0) {
                        $firstAnswerList.parent().before(gradeHtml);
                    } else {
                        $quizContainer.prepend(gradeHtml);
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
                        $quizContainer.data('is-retrying', true);
                        
                        // HACK DE MEMORIA: Borramos la memoria del Vigilante para que procese el Intento 2
                        $('body').removeData('recolored'); 

                        $('.custom_grade_container').remove();
                        
                        $('.o_wslides_quiz_answer').removeClass('list-group-item-success list-group-item-danger').css({'background-color': '', 'color': ''});
                        $('.o_wslides_quiz_answer i.fa-check-circle, .o_wslides_quiz_answer i.fa-times-circle').addClass('d-none');
                        $('.o_wslides_quiz_answer i.fa-circle').removeClass('d-none');
                        
                        $('input[type="radio"]').prop('checked', false).prop('disabled', false);
                        
                        var $submitBtn = $('.o_wslides_js_lesson_quiz_submit');
                        $submitBtn.removeClass('d-none').prop('disabled', true);
                        
                        // HACK DEL BOTÓN: Odoo esconde los radios, así que escuchamos el click en la caja de respuesta
                        $('.o_wslides_quiz_answer').off('click.custom_retry').on('click.custom_retry', function() {
                            $submitBtn.prop('disabled', false).removeClass('disabled');
                        });
                        
                        $('.alert-danger, .alert-warning').hide();
                    });
                }
            }
        });
    }

    $(document).ajaxComplete(function(event, xhr, settings) {
        if (settings.url && settings.url.indexOf('/slides/slide/quiz/submit') !== -1) {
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

        // HACK DEL 0/20: Ahora detecta si el alumno falló todas las preguntas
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
});