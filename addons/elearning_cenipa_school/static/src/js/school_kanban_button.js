odoo.define('elearning_cenipa_school.school_kanban_button', function (require) {
    "use strict";

    var KanbanController = require('web.KanbanController');
    var KanbanView = require('web.KanbanView');
    var ListController = require('web.ListController');
    var ListView = require('web.ListView');
    var viewRegistry = require('web.view_registry');

    var SchoolKanbanController = KanbanController.extend({
        buttons_template: 'CenipaSchool.KanbanButtons',

        renderButtons: function ($node) {
            this._super.apply(this, arguments);
            if (this.$buttons) {
                var self = this;
                this.$buttons.on('click', '.o_cenipa_register_school_btn', function () {
                    self.do_action('elearning_cenipa_school.action_cenipa_school_register_wizard');
                });
            }
        },
    });

    var SchoolKanbanView = KanbanView.extend({
        config: _.extend({}, KanbanView.prototype.config, {
            Controller: SchoolKanbanController,
        }),
    });

    var SchoolListController = ListController.extend({
        buttons_template: 'CenipaSchool.ListButtons',

        renderButtons: function ($node) {
            this._super.apply(this, arguments);
            if (this.$buttons) {
                var self = this;
                this.$buttons.on('click', '.o_cenipa_register_school_btn', function () {
                    self.do_action('elearning_cenipa_school.action_cenipa_school_register_wizard');
                });
            }
        },
    });

    var SchoolListView = ListView.extend({
        config: _.extend({}, ListView.prototype.config, {
            Controller: SchoolListController,
        }),
    });

    viewRegistry.add('cenipa_school_kanban', SchoolKanbanView);
    viewRegistry.add('cenipa_school_list', SchoolListView);
});
