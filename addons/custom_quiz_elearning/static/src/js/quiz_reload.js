odoo.define('custom_quiz_elearning.quiz_behavior', function (require) {
    'use strict';

    var ajax = require('web.ajax');

    $(document).ajaxComplete(function(event, xhr, settings) {
        if (settings.url === '/slides/slide/quiz/submit') {
            if (xhr.responseJSON && xhr.responseJSON.result && xhr.responseJSON.result.completed) {
                // Rompe el hielo (quita el bloqueo de pantalla)
                $('body').removeClass('modal-open');
                $('.modal-backdrop').remove();
                
                window.location.reload(true);
            }
        }
    });

    // ====================================================================
    // MOSTRAR RESPUESTAS REALES DEL USUARIO (Al cargar la página)
    // ====================================================================
    $(document).ready(function () {
        
        function recolorQuiz() {
            var $quiz = $('.o_wslides_js_lesson_quiz');
            var slideId = $quiz.data('id');
            
            // Si el quiz está en pantalla y Odoo ya pintó sus respuestas verdes por defecto
            if (slideId && $('.o_wslides_quiz_answer.list-group-item-success').length > 0) {
                
                ajax.jsonRpc('/custom_quiz/get_last_answers', 'call', {
                    'slide_id': slideId
                }).then(function (userAnswers) {
                    if (userAnswers && userAnswers.length > 0) {
                        
                        // A. BORRAMOS LOS COLORES FALSOS DE ODOO
                        $('.o_wslides_quiz_answer').removeClass('list-group-item-success list-group-item-danger');
                        $('.o_wslides_quiz_answer i.fa-check-circle').addClass('d-none');
                        $('.o_wslides_quiz_answer i.fa-times-circle').addClass('d-none');
                        $('.o_wslides_quiz_answer i.fa-circle').removeClass('d-none');

                        // B. PINTAMOS LAS MARCAS REALES DEL USUARIO
                        userAnswers.forEach(function(ans) {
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
                    }
                });
                return true; 
            }
            return false; 
        }

        var interval = setInterval(function() {
            if (recolorQuiz()) {
                clearInterval(interval);
            }
        }, 1000);
    });
});