odoo.define('cenipa.video_tracker', function (require) {
    'use strict';

    var publicWidget = require('web.public.widget');
    var ajax = require('web.ajax');

    publicWidget.registry.CenipaVideoTracker = publicWidget.Widget.extend({
        selector: '.o_wslides_fs_main, .o_wslides_lesson_main', 
        
        init: function () {
            this._super.apply(this, arguments);
            this.accumulatedTime = 0;
            this.pingInterval = null;
            this.slideId = null;
            this.isVideoPlaying = false; 
            
            this.onMessageBound = this._onWindowMessage.bind(this);
        },

        start: function () {
            var self = this;
            
            var slideId = this.$el.data('slide-id') || 
                          $('.o_wslides_fs_sidebar_list_item.active').data('id') || 
                          $('#document').data('id');

            if (!slideId) {
                var match = window.location.pathname.match(/-(\d+)(?:\?|$)/);
                if (match) slideId = match[1];
            }

            if (slideId) {
                console.log("🟢 Cenipa Tracker Listo. ID del contenido:", slideId);
                this.slideId = slideId;
                
                window.addEventListener('message', this.onMessageBound);
                this._setupYoutubeIframe();
                this.pingInterval = setInterval(function () {
                    if (self.isVideoPlaying) {
                        self.accumulatedTime += 10; 
                        console.log("⏱️ Acumulado:", self.accumulatedTime);

                        if (self.accumulatedTime >= 30) { 
                            self._sendTimeToServer(self.slideId, self.accumulatedTime);
                            self.accumulatedTime = 0; 
                        }
                    }
                }, 10000);
            }
            return this._super.apply(this, arguments);
        },

        destroy: function () {
            if (this.pingInterval) clearInterval(this.pingInterval);
            window.removeEventListener('message', this.onMessageBound);
            this._super.apply(this, arguments);
        },

        _setupYoutubeIframe: function () {
            var self = this;
            var $iframe = this.$('iframe[src*="youtube.com"], iframe[src*="youtube-nocookie.com"]');

            if ($iframe.length > 0) {
                var iframe = $iframe[0];
                var src = $iframe.attr('src');

                if (src.indexOf('enablejsapi=1') === -1) {
                    var separator = src.indexOf('?') !== -1 ? '&' : '?';
                    $iframe.attr('src', src + separator + 'enablejsapi=1');
                    console.log("🔧 Inyectando 'enablejsapi=1'...");

                    $iframe.on('load', function () {
                        self._sendYoutubeHandshake(iframe);
                    });
                } else {
                    this._sendYoutubeHandshake(iframe);
                }
            } else {
                console.log("⚠️ No se encontró ningún video de YouTube en esta pantalla.");
            }
        },

        _sendYoutubeHandshake: function (iframe) {
            try {
                console.log("🤝 Enviando protocolo de conexión a YouTube...");
                iframe.contentWindow.postMessage(JSON.stringify({
                    "event": "listening",
                    "id": 1,
                    "channel": "widget"
                }), '*');
            } catch (e) {
                console.error("❌ Error al conectar con YouTube:", e);
            }
        },

        _onWindowMessage: function (e) {
            try {
                if (e.origin && !e.origin.includes('youtube')) return;

                var data = typeof e.data === 'string' ? JSON.parse(e.data) : e.data;
                var state = null;
                if (data.event === 'infoDelivery' && data.info && data.info.playerState !== undefined) {
                    state = data.info.playerState;
                } else if (data.event === 'onStateChange' && data.info !== undefined) {
                    state = data.info;
                }

                if (state !== null) {
                    if (state === 1) { 
                        this.isVideoPlaying = true;
                    } else if ([0, 2].includes(state)) {
                        this.isVideoPlaying = false;
                        
                        if (this.accumulatedTime > 0) {
                            console.log("💾 Guardando residuo antes de pausar:", this.accumulatedTime);
                            this._sendTimeToServer(this.slideId, this.accumulatedTime);
                            this.accumulatedTime = 0; 
                        }
                    }
                }
            } catch (err) {
                // Evitamos que errores de otros plugins rompan nuestro código
            }
        },

        _sendTimeToServer: function (slideId, secondsWatched) {
            ajax.jsonRpc('/cenipa/track_video_time', 'call', {
                'slide_id': slideId,
                'time_watched': secondsWatched 
            }).then(function (result) {
                if (result.success) {
                    console.log("✅ Tiempo guardado:", secondsWatched, "segundos.");
                }
            });
        }
    });
});