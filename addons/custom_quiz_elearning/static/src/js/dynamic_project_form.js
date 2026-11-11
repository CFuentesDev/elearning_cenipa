odoo.define('custom_quiz_elearning.dynamic_project_form', function (require) {
    "use strict";
    // CACHE_BUST_ID: 1782300
    window.CENIPA_DYNAMIC_FORM_VERSION = '20261111_085500';
    console.log('[CENIPA] DynamicProjectForm v20261111_085500 initializing...');

    const publicWidget = require('web.public.widget');
    const ajax = require('web.ajax');
    const { Component, tags } = owl;
    const { xml } = tags;
    const { useState, onWillStart } = owl.hooks;

    function formatErrorMessage(err) {
        if (!err) return "Error en la operación.";
        if (typeof err === 'string') return err;
        if (err.data && err.data.message) {
            if (typeof err.data.message === 'string') return err.data.message;
            if (err.data.message.message && typeof err.data.message.message === 'string') return err.data.message.message;
        }
        if (err.message && typeof err.message === 'string') return err.message;
        if (err.error && err.error.data && err.error.data.message) {
            return err.error.data.message;
        }
        try {
            return JSON.stringify(err);
        } catch (e) {
            return String(err);
        }
    }

    function parseNumber(val) {
        if (val === null || val === undefined || val === '') return 0;
        if (typeof val === 'number') return isNaN(val) ? 0 : val;
        let str = String(val).trim();
        if (str.includes(',') && str.includes('.')) {
            if (str.indexOf('.') < str.indexOf(',')) {
                str = str.replace(/\./g, '').replace(',', '.');
            } else {
                str = str.replace(/,/g, '');
            }
        } else if (str.includes(',')) {
            str = str.replace(',', '.');
        }
        const num = parseFloat(str);
        return isNaN(num) ? 0 : num;
    }

    function getCellValue(row, colId) {
        if (!row || !row.cells) return '';
        const val = row.cells[colId] !== undefined ? row.cells[colId] : row.cells[String(colId)];
        return (val !== undefined && val !== null) ? val : '';
    }

    function isComputedMultiplyColumn(col, field) {
        if (!col) return false;
        if (col.type === 'computed_multiply') return true;
        const cName = (col.name || '').toLowerCase();
        if (cName.includes('total')) {
            if (field && field.columns) {
                const hasQty = field.columns.some(c => /cantida|cant\b|unidades|meta/i.test(c.name || ''));
                const hasCost = field.columns.some(c => /(costo|precio|unitario|valor|monto)/i.test(c.name || ''));
                if (hasQty && hasCost) return true;
            }
            const fName = field ? (field.name || '').toLowerCase() : '';
            if (fName.includes('desglose') || fName.includes('gasto')) return true;
        }
        return false;
    }

    function isComputedSumHorizontalColumn(col, field) {
        if (!col) return false;
        if (col.type === 'computed_sum_horizontal') return true;
        if (isComputedMultiplyColumn(col, field)) return false;
        const cName = (col.name || '').toLowerCase();
        const fName = field ? (field.name || '').toLowerCase() : '';
        return cName.includes('total') && (fName.includes('distribuci') || fName.includes('presupuesto') || fName.includes('cronograma') || fName.includes('financiera'));
    }

    function isNumericCol(col, field) {
        if (!col) return false;
        if (['float', 'integer', 'computed_multiply', 'computed_sum_horizontal'].includes(col.type)) return true;
        if (isComputedMultiplyColumn(col, field) || isComputedSumHorizontalColumn(col, field)) return true;
        const cName = (col.name || '').toLowerCase();
        return cName.includes('total') || cName.includes('monto') || cName.includes('costo') || cName.includes('precio') || cName.includes('cantidad');
    }

    function calculateRowMultiply(row, field, col) {
        if (!row || !row.cells || !field || !field.columns) return "0.00";
        
        if (!col) {
            col = field.columns.find(c => isComputedMultiplyColumn(c, field) || c.type === 'computed_multiply');
        }

        // Prioridad 1: Columnas configuradas explícitamente en el backend (multiply_col1_id y multiply_col2_id)
        if (col && col.multiply_col1_id && col.multiply_col2_id) {
            const raw1 = getCellValue(row, col.multiply_col1_id);
            const raw2 = getCellValue(row, col.multiply_col2_id);
            if (raw1 !== '' && raw2 !== '') {
                const val1 = parseNumber(raw1);
                const val2 = parseNumber(raw2);
                return (val1 * val2).toFixed(2);
            }
        }

        // Prioridad 2: Buscar columnas específicas de Cantidad y Costo Unitario/Precio
        const qtyCol = (col && col.multiply_col1_id) ? field.columns.find(c => c.id === col.multiply_col1_id) : field.columns.find(c => /cantida|cant\b|unidades|meta/i.test(c.name || ''));
        const costCol = (col && col.multiply_col2_id) ? field.columns.find(c => c.id === col.multiply_col2_id) : field.columns.find(c => /(costo|precio|unitario|valor)/i.test(c.name || ''));

        if (qtyCol && costCol) {
            const rawQty = getCellValue(row, qtyCol.id);
            const rawCost = getCellValue(row, costCol.id);
            if (rawQty !== '' && rawCost !== '') {
                const qty = parseNumber(rawQty);
                const cost = parseNumber(rawCost);
                return (qty * cost).toFixed(2);
            }
        }

        // Prioridad 3: Si la celda de esta fila ya cuenta con un total guardado numérico:
        const targetCol = col || field.columns.find(c => isComputedMultiplyColumn(c, field) || c.type === 'computed_multiply' || (c.name || '').toLowerCase().includes('total'));
        if (targetCol) {
            const saved = getCellValue(row, targetCol.id);
            if (saved !== '' && parseNumber(saved) > 0) {
                return parseNumber(saved).toFixed(2);
            }
        }

        // Fallback: multiplicar columnas numéricas que no sean de total ni autosecuencia
        let prod = 1;
        let count = 0;
        field.columns.forEach(c => {
            if (!isComputedMultiplyColumn(c, field) && !isComputedSumHorizontalColumn(c, field) && !/total/i.test(c.name || '') && c.type !== 'auto_sequence') {
                const raw = getCellValue(row, c.id);
                if (raw !== '') {
                    prod *= parseNumber(raw);
                    count++;
                }
            }
        });
        return count >= 2 ? prod.toFixed(2) : "0.00";
    }

    function calculateRowSum(row, field) {
        let sum = 0;
        if (!row || !row.cells || !field || !field.columns) return "0.00";
        field.columns.forEach(c => {
            if (!isComputedMultiplyColumn(c, field) && !isComputedSumHorizontalColumn(c, field) && !/total/i.test(c.name || '') && c.type !== 'auto_sequence') {
                const raw = getCellValue(row, c.id);
                if (raw !== '') {
                    sum += parseNumber(raw);
                }
            }
        });
        return sum.toFixed(2);
    }

    function calculateTableVerticalSum(field, schema, compositeValues, values) {
        if (!field) return "0.00";
        let sum = 0;
        let targetFieldId = null;
        let targetCol = null;

        if (field.target_column_id && schema) {
            for (const f of schema) {
                if (f.type === 'composite' && f.columns) {
                    const foundCol = f.columns.find(c => c.id === field.target_column_id);
                    if (foundCol) {
                        targetFieldId = f.id;
                        targetCol = foundCol;
                        break;
                    }
                }
            }
        }

        if (!targetFieldId && schema) {
            // Fallback inteligente: buscar en la fase actual alguna tabla composite con columna de Total o Monto
            for (const f of schema) {
                if (f.type === 'composite' && f.columns) {
                    const foundCol = f.columns.find(c => (c.name || '').toLowerCase().includes('total') || c.type === 'computed_multiply' || (c.name || '').toLowerCase().includes('monto'));
                    if (foundCol) {
                        targetFieldId = f.id;
                        targetCol = foundCol;
                        break;
                    }
                }
            }
        }

        if (targetFieldId && compositeValues && compositeValues[targetFieldId]) {
            const colId = targetCol ? targetCol.id : field.target_column_id;
            const targetField = schema ? schema.find(f => f.id === targetFieldId) : null;
            compositeValues[targetFieldId].forEach(row => {
                if (targetCol && targetField && isComputedMultiplyColumn(targetCol, targetField)) {
                    sum += parseNumber(calculateRowMultiply(row, targetField, targetCol));
                } else if (targetCol && targetField && isComputedSumHorizontalColumn(targetCol, targetField)) {
                    sum += parseNumber(calculateRowSum(row, targetField));
                } else if (colId) {
                    const raw = getCellValue(row, colId);
                    if (raw !== '') {
                        sum += parseNumber(raw);
                    }
                }
            });
        }

        // Fallback proactivo 1: si la suma dio 0, revisar si otra tabla composite en la fase (ej. Desglose de Gastos) tiene totales calculados > 0
        if (sum === 0 && schema && compositeValues) {
            for (const f of schema) {
                if (f.id !== targetFieldId && f.type === 'composite' && f.columns && compositeValues[f.id] && compositeValues[f.id].length > 0) {
                    const compCol = f.columns.find(c => isComputedMultiplyColumn(c, f) || isComputedSumHorizontalColumn(c, f) || (c.name || '').toLowerCase().includes('total'));
                    if (compCol) {
                        let altSum = 0;
                        compositeValues[f.id].forEach(row => {
                            if (isComputedMultiplyColumn(compCol, f)) {
                                altSum += parseNumber(calculateRowMultiply(row, f, compCol));
                            } else if (isComputedSumHorizontalColumn(compCol, f)) {
                                altSum += parseNumber(calculateRowSum(row, f));
                            } else {
                                const raw = getCellValue(row, compCol.id);
                                if (raw !== '') {
                                    altSum += parseNumber(raw);
                                }
                            }
                        });
                        if (altSum > 0) {
                            sum = altSum;
                            break;
                        }
                    }
                }
            }
        }

        // Fallback proactivo 2: si aún es 0, verificar si el valor ya viene precargado en values
        if (sum === 0 && field && values && values[field.id] && parseNumber(values[field.id]) > 0) {
            sum = parseNumber(values[field.id]);
        }

        return sum.toFixed(2);
    }

    function calculateColumnVerticalTotal(fieldId, col, schema, compositeValues) {
        const field = schema ? schema.find(f => f.id === fieldId) : null;
        if (!isNumericCol(col, field)) {
            return '';
        }
        let sum = 0;
        const rows = (compositeValues && compositeValues[fieldId]) ? compositeValues[fieldId] : [];
        const isMul = isComputedMultiplyColumn(col, field);
        const isSumH = isComputedSumHorizontalColumn(col, field);

        rows.forEach(row => {
            if (isMul) {
                if (field) {
                    const mul = parseNumber(calculateRowMultiply(row, field, col));
                    if (mul > 0) {
                        sum += mul;
                    } else {
                        const raw = getCellValue(row, col.id);
                        sum += parseNumber(raw);
                    }
                }
            } else if (isSumH) {
                if (field) {
                    const hSum = parseNumber(calculateRowSum(row, field));
                    if (hSum > 0) {
                        sum += hSum;
                    } else {
                        const raw = getCellValue(row, col.id);
                        sum += parseNumber(raw);
                    }
                }
            } else {
                const raw = getCellValue(row, col.id);
                if (raw !== '') {
                    sum += parseNumber(raw);
                }
            }
        });
        return sum.toFixed(2);
    }

    class DynamicProjectForm extends Component {
        setup() {
            this.state = useState({
                loading: true,
                saving: false,
                isDirty: false,
                error: null,
                successMessage: null,
                schema: [],
                values: {},
                feedback: {},
                compositeValues: {},
                compositeFeedback: {},
                columnTotals: {},
                sumTableFormatted: {},
                sumTableVes: {},
                sumTableHasValue: {},
                formattedBcvRate: '1.00',
                phaseName: '',
                selectedPhaseId: this.props.phaseId || null,
                phasesStatus: [],
                continuousMode: false,
                deliverableState: false,
                isReadonly: false,
                showFeedback: false,
                activeTab: '',
                quickCreateModal: false,
                quickCreateData: { name: '', uom_category_id: '', list_price: '' },
                quickCreateTarget: { col: null, row: null, fieldId: null },
                uomCategoryOptions: [],
                currentRate: 1.0
            });

            // Exposición de funciones puras de módulo
            this.parseNumber = parseNumber;
            this.getCellValue = getCellValue;
            this.isComputedMultiplyColumn = isComputedMultiplyColumn;
            this.isComputedSumHorizontalColumn = isComputedSumHorizontalColumn;
            this.isNumericCol = isNumericCol;
            this.calculateRowMultiply = calculateRowMultiply;
            this.calculateRowSum = calculateRowSum;
            this.calculateTableVerticalSum = calculateTableVerticalSum;
            this.calculateColumnVerticalTotal = calculateColumnVerticalTotal;

            // Bindeo de métodos requeridos por el contexto del template QWeb y robustez
            this.String = this.String.bind(this);
            this.parseFloat = this.parseFloat.bind(this);
            this.getHorizontalMultiply = this.getHorizontalMultiply.bind(this);
            this.getHorizontalSum = this.getHorizontalSum.bind(this);
            this.getTableVerticalSum = this.getTableVerticalSum.bind(this);
            this.hasValidTableSum = this.hasValidTableSum.bind(this);
            this.formatVesTableSum = this.formatVesTableSum.bind(this);
            this.getFormattedCurrentRate = this.getFormattedCurrentRate.bind(this);
            this.getColumnVerticalTotal = this.getColumnVerticalTotal.bind(this);
            this.hasNumericColumn = this.hasNumericColumn.bind(this);

            onWillStart(async () => {
                await this.loadSchema();
            });
        }

        String(val) {
            return '' + (val !== undefined && val !== null ? val : '');
        }

        parseFloat(val) {
            return parseNumber(val);
        }

        async loadSchema(targetPhaseId) {
            this.state.loading = true;
            this.state.error = null;
            try {
                const rpcParams = { project_id: this.props.projectId };
                const phaseToLoad = targetPhaseId || this.state.selectedPhaseId || this.props.phaseId;
                if (phaseToLoad) {
                    rpcParams.phase_id = phaseToLoad;
                }
                const result = await ajax.rpc('/project/form/schema', rpcParams);

                if (result.error) {
                    this.state.error = result.error;
                } else {
                    this.state.schema = result.schema || [];
                    const rawValRate = result.values && parseFloat(result.values.exchange_rate);
                    const bcvRate = parseFloat(result.current_bcv_rate);
                    this.state.currentRate = (rawValRate && rawValRate > 1.0 && rawValRate < 100000.0) ? rawValRate : (bcvRate || 1.0);
                    this.state.current_bcv_rate = bcvRate || this.state.currentRate;
                    this.state.formattedBcvRate = (this.state.currentRate || 1.0).toFixed(2);
                    this.state.activeTab = (this.state.schema.length > 0) ? (this.state.schema[0].tab || 'General') : '';
                    this.state.values = result.values || {};
                    if (this.state.schema) {
                        this.state.schema.forEach(field => {
                            if (field.type === 'composite' && field.columns) {
                                field.columns.forEach(col => {
                                    col.is_computed = isComputedMultiplyColumn(col, field) || isComputedSumHorizontalColumn(col, field);
                                    col.is_numeric = isNumericCol(col, field);
                                });
                                field.has_numeric_columns = field.columns.some(c => c.is_numeric);
                            }
                            if (field.type !== 'composite') {
                                if (this.state.values[field.id] === undefined || this.state.values[field.id] === null || this.state.values[field.id] === false) {
                                    if (field.type === 'integer' || field.type === 'float') {
                                        this.state.values[field.id] = 0;
                                    } else {
                                        this.state.values[field.id] = '';
                                    }
                                }
                            }
                        });
                    }
                    this.state.feedback = result.feedback || {};
                    this.state.compositeValues = result.composite_values || {};
                    this.state.compositeFeedback = result.composite_feedback || {};
                    this.state.phaseName = result.phase_name || '';
                    this.state.selectedPhaseId = result.phase_id || (this.props.phaseId || null);
                    this.state.phasesStatus = result.phases_status || [];
                    this.state.continuousMode = !!result.continuous_mode;
                    this.state.deliverableState = result.deliverable_state || false;
                    this.state.isReadonly = ['delivered', 'approved'].includes(this.state.deliverableState);
                    this.state.showFeedback = ['approved', 'needs_modification', 'rejected'].includes(this.state.deliverableState);
                    this.state.isDirty = false;
                    
                    if (this.state.schema) {
                        this.state.schema.filter(f => f.type === 'composite').forEach(f => {
                            this.updateAutoSequences(f.id);
                        });
                        this.recomputeAllFormTotals();
                    }
                }
            } catch (error) {
                console.error("Error loading schema:", error);
                this.state.error = formatErrorMessage(error);
            } finally {
                this.state.loading = false;
            }
        }

        recomputeAllFormTotals() {
            if (!this.state.schema) return;

            const newColTotals = {};
            const newSumTableFormatted = {};
            const newSumTableVes = {};
            const newSumTableHasValue = {};
            const rate = parseNumber(this.state.currentRate) || 1.0;
            this.state.formattedBcvRate = rate.toFixed(2);

            // 1. Recorrer tablas compuestas y computar celdas de fila (multiplicación y suma horizontal)
            this.state.schema.filter(f => f.type === 'composite').forEach(f => {
                const rows = this.state.compositeValues[f.id] || [];
                const colTotals = {};
                
                if (f.columns) {
                    f.columns.forEach(c => {
                        c.is_computed = isComputedMultiplyColumn(c, f) || isComputedSumHorizontalColumn(c, f);
                        c.is_numeric = isNumericCol(c, f);
                        colTotals[c.id] = 0;
                        colTotals[String(c.id)] = 0;
                    });
                    f.has_numeric_columns = f.columns.some(c => c.is_numeric);
                }

                rows.forEach(row => {
                    if (!row.cells) row.cells = {};
                    if (f.columns) {
                        f.columns.forEach(c => {
                            if (isComputedMultiplyColumn(c, f)) {
                                const mul = calculateRowMultiply(row, f, c);
                                row.cells[c.id] = mul;
                                row.cells[String(c.id)] = mul;
                            } else if (isComputedSumHorizontalColumn(c, f)) {
                                const sumH = calculateRowSum(row, f);
                                row.cells[c.id] = sumH;
                                row.cells[String(c.id)] = sumH;
                            }

                            // Acumular verticalmente si es columna numérica o calculada
                            if (isNumericCol(c, f)) {
                                const raw = getCellValue(row, c.id);
                                if (raw !== '') {
                                    const num = parseNumber(raw);
                                    colTotals[c.id] = (colTotals[c.id] || 0) + num;
                                    colTotals[String(c.id)] = colTotals[c.id];
                                }
                            }
                        });
                    }
                });

                // Formatear totales verticales de columnas para el footer
                const formattedColTotals = {};
                if (f.columns) {
                    f.columns.forEach(c => {
                        if (isNumericCol(c, f)) {
                            formattedColTotals[c.id] = (colTotals[c.id] || 0).toFixed(2);
                            formattedColTotals[String(c.id)] = formattedColTotals[c.id];
                        } else {
                            formattedColTotals[c.id] = '';
                            formattedColTotals[String(c.id)] = '';
                        }
                    });
                }
                newColTotals[f.id] = formattedColTotals;
            });
            this.state.columnTotals = newColTotals;

            // 2. Recorrer campos computed_sum_table y actualizar state.values[f.id] y formateados
            this.state.schema.filter(f => f.type === 'computed_sum_table').forEach(f => {
                const total = calculateTableVerticalSum(f, this.state.schema, this.state.compositeValues, this.state.values);
                const num = parseNumber(total);
                this.state.values[f.id] = num;
                this.state.values[String(f.id)] = num;
                const formatted = num.toFixed(2);
                newSumTableFormatted[f.id] = formatted;
                newSumTableFormatted[String(f.id)] = formatted;
                newSumTableHasValue[f.id] = num > 0;
                newSumTableHasValue[String(f.id)] = num > 0;
                const ves = (num * rate).toLocaleString('es-VE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                newSumTableVes[f.id] = ves;
                newSumTableVes[String(f.id)] = ves;
            });
            this.state.sumTableFormatted = newSumTableFormatted;
            this.state.sumTableHasValue = newSumTableHasValue;
            this.state.sumTableVes = newSumTableVes;

            // 3. Forzar refresco reactivo
            this.state.compositeValues = Object.assign({}, this.state.compositeValues);
            this.state.values = Object.assign({}, this.state.values);
        }

        async switchPhase(phaseId) {
            if (this.state.selectedPhaseId === phaseId) return;
            if (this.state.isDirty) {
                if (!confirm("Tienes cambios sin guardar en esta fase. Si cambias de fase sin guardar, dichos cambios se perderán. ¿Deseas continuar?")) {
                    return;
                }
            }
            await this.loadSchema(phaseId);
        }

        get tabs() {
            if (!this.state.schema) return [];
            const tabNames = new Set(this.state.schema.map(f => f.tab || 'General'));
            return Array.from(tabNames);
        }

        get fieldsByTab() {
            const grouped = {};
            this.tabs.forEach(t => grouped[t] = []);
            if (this.state.schema) {
                this.state.schema.forEach(f => {
                    grouped[f.tab || 'General'].push(f);
                });
            }
            return grouped;
        }

        setTab(tabName) {
            this.state.activeTab = tabName;
        }

        markDirty() {
            if (!this.state.isReadonly) {
                this.state.isDirty = true;
            }
        }

        onSimpleFieldChange(ev, fieldId) {
            const val = ev.target.value;
            this.state.values[fieldId] = val;
            this.markDirty();
        }

        _preparePayloads() {
            const dataPayload = JSON.parse(JSON.stringify(this.state.values));
            if (this.state.schema) {
                this.state.schema.filter(f => f.type === 'computed_sum_table').forEach(f => {
                    dataPayload[f.id] = calculateTableVerticalSum(f, this.state.schema, this.state.compositeValues, this.state.values);
                });
            }
            const compositePayload = JSON.parse(JSON.stringify(this.state.compositeValues));
            if (this.state.schema) {
                this.state.schema.forEach(field => {
                    if (field.type === 'composite' && field.columns && compositePayload[field.id]) {
                        const compCols = field.columns.filter(c => isComputedSumHorizontalColumn(c, field) || isComputedMultiplyColumn(c, field));
                        if (compCols.length > 0) {
                            compositePayload[field.id].forEach(row => {
                                compCols.forEach(col => {
                                    if (isComputedSumHorizontalColumn(col, field)) {
                                        const hSum = calculateRowSum(row, field);
                                        row.cells[col.id] = hSum;
                                        row.cells[String(col.id)] = hSum;
                                    } else if (isComputedMultiplyColumn(col, field)) {
                                        const hMul = calculateRowMultiply(row, field, col);
                                        row.cells[col.id] = hMul;
                                        row.cells[String(col.id)] = hMul;
                                    }
                                });
                            });
                        }
                    }
                });
            }
            return { dataPayload, compositePayload };
        }

        async submitForm(ev) {
            if (ev) {
                ev.preventDefault();
            }
            if (this.state.saving) {
                return;
            }
            this.state.saving = true;
            this.state.successMessage = null;
            this.state.error = null;

            try {
                console.log("Iniciando guardado de formulario...");
                const { dataPayload, compositePayload } = this._preparePayloads();

                const result = await ajax.rpc('/project/form/submit', {
                    project_id: this.props.projectId,
                    phase_id: this.state.selectedPhaseId,
                    data: dataPayload,
                    composite_data: compositePayload
                });

                if (result.success) {
                    this.state.isDirty = false;
                    this.state.successMessage = "¡Datos guardados exitosamente!";
                    setTimeout(() => {
                        this.state.successMessage = null;
                    }, 3500);
                } else {
                    this.state.error = result.error || "Error al guardar los datos.";
                }
            } catch (error) {
                console.error("Error submitting form:", error);
                const rawMsg = formatErrorMessage(error);
                this.state.error = rawMsg;
                alert("Ocurrió un error al guardar: " + rawMsg);
            } finally {
                this.state.saving = false;
            }
        }

        addRow(fieldId) {
            if (this.state.isReadonly) return;
            if (!this.state.compositeValues[fieldId]) {
                this.state.compositeValues[fieldId] = [];
            }
            const field = this.state.schema ? this.state.schema.find(f => f.id === fieldId) : null;
            const newCells = {};
            if (field && field.columns) {
                field.columns.forEach(c => {
                    if (isComputedSumHorizontalColumn(c, field) || isComputedMultiplyColumn(c, field)) {
                        newCells[c.id] = '0.00';
                        newCells[String(c.id)] = '0.00';
                    } else if (c.type === 'float' || c.type === 'integer') {
                        newCells[c.id] = '';
                        newCells[String(c.id)] = '';
                    }
                });
            }
            this.state.compositeValues[fieldId].push({ cells: newCells });
            this.updateAutoSequences(fieldId);
            this.recomputeAllFormTotals();
            this.markDirty();
        }

        removeRow(fieldId, rowIndex) {
            if (this.state.isReadonly) return;
            this.state.compositeValues[fieldId].splice(rowIndex, 1);
            this.updateAutoSequences(fieldId);
            this.recomputeAllFormTotals();
            this.markDirty();
        }

        updateAutoSequences(fieldId) {
            const field = this.state.schema.find(f => f.id === fieldId);
            if (!field || !field.columns) return;
            const seqCols = field.columns.filter(c => c.type === 'auto_sequence');
            if (seqCols.length === 0) return;
            
            const rows = this.state.compositeValues[fieldId] || [];
            rows.forEach((row, index) => {
                seqCols.forEach(col => {
                    const format = col.sequence_format || '{0}';
                    row.cells[col.id] = format.replace(/\{0(?::0?(\d+)d)?\}/g, (match, pad) => {
                        return pad ? String(index + 1).padStart(parseInt(pad, 10), '0') : String(index + 1);
                    });
                });
            });
        }

        getCorrelativeOptions(col) {
            const options = [];
            if (!col.correlative_field_id || !col.correlative_column_id) {
                console.warn("Faltan datos de correlación en columna:", col);
                return options;
            }
            
            const sourceRows = this.state.compositeValues[col.correlative_field_id];
            if (!sourceRows || sourceRows.length === 0) {
                console.log("No hay sourceRows para", col.correlative_field_id, "State:", this.state.compositeValues);
                return options;
            }
            
            sourceRows.forEach((row, idx) => {
                const val = row.cells[col.correlative_column_id];
                console.log(`Evaluando sourceRow ${idx}:`, row, "val:", val, "para col", col.correlative_column_id);
                if (val) {
                    options.push({ id: val, name: val });
                }
            });
            console.log("Opciones generadas para col", col.id, ":", options);
            return options;
        }

        getMany2oneOptions(col, row) {
            if (!col.m2o_options) return [];
            if (col.parent_column_id) {
                const parentValue = row.cells[col.parent_column_id];
                console.log(`Column ${col.name} depends on ${col.parent_column_id}. parentValue is ${parentValue}. Total options: ${col.m2o_options.length}`);
                if (!parentValue) return [];
                const filtered = col.m2o_options.filter(o => o.parent_id == parentValue);
                console.log(`Filtered options length: ${filtered.length}`, filtered);
                return filtered;
            }
            return col.m2o_options;
        }

        onMany2oneChange(ev, col, row, fieldId) {
            const selectedId = ev.target.value;
            // Manually set value since t-on-change can override t-model in OWL
            row.cells[col.id] = selectedId;
            
            // Handle related_values auto-population
            const opt = col.m2o_options ? col.m2o_options.find(o => o.id == selectedId) : null;
            console.log("Selected opt for related values:", opt);
            if (opt && opt.related_values) {
                for (const [rColId, rVal] of Object.entries(opt.related_values)) {
                    console.log(`Setting related field ${rColId} to ${rVal}`);
                    row.cells[rColId] = rVal;
                }
            }
        }

        async openQuickCreate(col, row, fieldId) {
            this.state.quickCreateTarget = { col, row, fieldId };
            this.state.quickCreateData = { name: '', uom_category_id: '', list_price: '' };
            if (this.state.uomCategoryOptions.length === 0) {
                try {
                    this.state.uomCategoryOptions = await ajax.rpc('/project/native/options', { model: 'uom.category' });
                } catch (e) {
                    console.error("Error loading UoM Categories", e);
                }
            }
            this.state.quickCreateModal = true;
        }

        closeQuickCreate() {
            this.state.quickCreateModal = false;
        }

        async saveQuickCreate() {
            const { name, uom_category_id, list_price } = this.state.quickCreateData;
            if (!name) {
                alert("El nombre es obligatorio");
                return;
            }
            
            try {
                this.state.saving = true;
                const result = await ajax.rpc('/project/form/create_product', {
                    name: name,
                    uom_category_id: uom_category_id,
                    list_price: list_price
                });
                
                if (result.success || result.status === 'success') {
                    const { col, row } = this.state.quickCreateTarget;
                    if (!col.m2o_options) col.m2o_options = [];
                    
                    const newOpt = {
                        id: result.product_id,
                        name: result.product_name,
                        related_values: result.related_values || {}
                    };
                    col.m2o_options.push(newOpt);
                    
                    // Auto-select and trigger related fields
                    row.cells[col.id] = result.product_id;
                    if (newOpt.related_values) {
                        for (const [rColId, rVal] of Object.entries(newOpt.related_values)) {
                            row.cells[rColId] = rVal;
                        }
                    }
                    this.closeQuickCreate();
                } else {
                    alert(result.error || "Error al crear el producto");
                }
            } catch (error) {
                console.error("Error creating quick product:", error);
                const rawMsg = formatErrorMessage(error);
                alert("Error al crear el producto: " + rawMsg);
            } finally {
                this.state.saving = false;
            }
        }

        async submitDeliverable() {
            if (this.state.isReadonly || this.state.saving) return;
            if (!confirm("¿Estás seguro de enviar esta fase a revisión? Una vez enviada, quedará registrada y podrás continuar cargando las siguientes fases.")) {
                return;
            }
            this.state.saving = true;
            this.state.error = null;

            try {
                // Validar campos requeridos en la fase actual antes de enviar
                const missingRequired = [];
                for (const field of this.state.schema) {
                    if (field.required) {
                        if (field.type === 'composite') {
                            const rows = this.state.compositeValues[field.id];
                            if (!rows || rows.length === 0) {
                                missingRequired.push(`"${field.name}" (Debe agregar al menos una fila)`);
                            } else {
                                const reqCols = (field.columns || []).filter(c => c.required);
                                for (let rIdx = 0; rIdx < rows.length; rIdx++) {
                                    const row = rows[rIdx];
                                    for (const col of reqCols) {
                                        const cellVal = row.cells ? row.cells[col.id] : null;
                                        if (cellVal === null || cellVal === undefined || String(cellVal).trim() === '') {
                                            missingRequired.push(`Columna "${col.name}" en la fila ${rIdx + 1} de "${field.name}"`);
                                        }
                                    }
                                }
                            }
                        } else {
                            const val = this.state.values[field.id];
                            if (val === null || val === undefined || String(val).trim() === '') {
                                missingRequired.push(`"${field.name}"`);
                            }
                        }
                    }
                }

                if (missingRequired.length > 0) {
                    this.state.error = `No se puede enviar a revisión. Los siguientes campos son obligatorios: ${missingRequired.join(', ')}`;
                    this.state.saving = false;
                    return;
                }

                // First, save the form data
                const { dataPayload, compositePayload } = this._preparePayloads();
                const saveResult = await ajax.rpc('/project/form/submit', {
                    project_id: this.props.projectId,
                    phase_id: this.state.selectedPhaseId,
                    data: dataPayload,
                    composite_data: compositePayload
                });

                if (!saveResult.success) {
                    this.state.error = formatErrorMessage(saveResult.error || "Error al guardar los datos antes de enviar.");
                    return;
                }

                // Then, submit the deliverable
                const deliverParams = {
                    project_id: this.props.projectId
                };
                if (this.state.selectedPhaseId) {
                    deliverParams.phase_id = this.state.selectedPhaseId;
                }
                const deliverResult = await ajax.rpc('/project/form/deliver', deliverParams);

                if (deliverResult.success) {
                    this.state.successMessage = deliverResult.message || "¡Fase enviada a revisión exitosamente!";
                    this.state.deliverableState = 'delivered';
                    this.state.isReadonly = true;
                    this.state.showFeedback = false;
                    this.state.isDirty = false;

                    // Actualizar estado de la fase en el selector
                    if (this.state.phasesStatus && this.state.selectedPhaseId) {
                        const curPhase = this.state.phasesStatus.find(p => p.id === this.state.selectedPhaseId);
                        if (curPhase) curPhase.state = 'delivered';
                    }

                    const nextPhaseId = deliverResult.next_phase_id;
                    setTimeout(async () => {
                        this.state.successMessage = null;
                        if (this.state.continuousMode && nextPhaseId) {
                            await this.loadSchema(nextPhaseId);
                        } else {
                            window.location.reload();
                        }
                    }, 1800);
                } else {
                    this.state.error = formatErrorMessage(deliverResult.error || "Error al enviar la fase a revisión.");
                }
            } catch (error) {
                console.error("Error submitting deliverable:", error);
                this.state.error = formatErrorMessage(error);
            } finally {
                this.state.saving = false;
            }
        }

        parseNumber(val) {
            return parseNumber(val);
        }

        isComputedMultiplyColumn(col, field) {
            return isComputedMultiplyColumn(col, field);
        }

        isComputedSumHorizontalColumn(col, field) {
            return isComputedSumHorizontalColumn(col, field);
        }

        isNumericCol(col, field) {
            return isNumericCol(col, field);
        }

        getHorizontalSum(row, field) {
            return calculateRowSum(row, field);
        }

        getHorizontalMultiply(row, field, col) {
            return calculateRowMultiply(row, field, col);
        }

        getTableVerticalSum(field) {
            return calculateTableVerticalSum(field, this.state.schema, this.state.compositeValues, this.state.values);
        }

        hasValidTableSum(field) {
            const sum = parseNumber(this.getTableVerticalSum(field));
            return (this.state.currentRate || 0) > 0 && sum > 0;
        }

        formatVesTableSum(field) {
            let sum = parseNumber(this.getTableVerticalSum(field));
            const rate = this.state.currentRate || 1.0;
            return (sum * rate).toLocaleString('es-VE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        }

        getFormattedCurrentRate() {
            return (this.state.currentRate || 1.0).toFixed(2);
        }

        parseFloat(val) {
            return parseNumber(val);
        }

        hasNumericColumn(field) {
            if (!field || !field.columns) return false;
            return field.columns.some(c => isNumericCol(c, field));
        }

        getColumnVerticalTotal(fieldId, col) {
            return calculateColumnVerticalTotal(fieldId, col, this.state.schema, this.state.compositeValues);
        }

        onCompositeCellInput(ev, fieldId, row, col) {
            const val = ev.target.value;
            if (!row.cells) {
                row.cells = {};
            }
            row.cells[col.id] = val;
            row.cells[String(col.id)] = val;

            this.recomputeAllFormTotals();
            this.markDirty();
        }

        getCellValue(row, colId) {
            return getCellValue(row, colId);
        }
    }

    class NativeProjectData extends Component {
        setup() {
            this.state = useState({
                loading: true,
                saving: false,
                values: {
                    transformation_id: '', historic_alignment_axis_id: '', strategic_impulse_line_id: '', action_focus_id: '',
                    state_id: '', municipality_id: '', parish_id: '',
                    commune_code: '', commune_name: '', commune_location: '',
                    start_date: '', funding_source: '', currency_id: '', total_amount_current_year: '',
                    exchange_rate: '', total_amount_ves: '',
                    participants: []
                },
                current_bcv_rate: 1.0,
                options: {
                    transformations: [], axes: [], lines: [], focuses: [],
                    states: [], municipalities: [], parishes: [], currencies: []
                },
                successMessage: null,
                error: null
            });

            onWillStart(async () => {
                await this.loadInitialData();
            });
        }

        async loadInitialData() {
            try {
                const data = await ajax.rpc('/project/native/data', { project_id: this.props.projectId });
                Object.assign(this.state.values, data);
                if (data.current_bcv_rate) {
                    this.state.current_bcv_rate = data.current_bcv_rate;
                }
                
                // Load root options
                this.state.options.transformations = await ajax.rpc('/project/native/options', { model: 'cenipa.plan.transformation' });
                this.state.options.states = await ajax.rpc('/project/native/options', { model: 'res.country.state' });
                this.state.options.currencies = await ajax.rpc('/project/native/options', { model: 'res.currency', domain: [['active', '=', true]] });
                
                // Load dependents if already set
                if (this.state.values.transformation_id) await this.loadDependent('historic_alignment_axis_id');
                if (this.state.values.historic_alignment_axis_id) await this.loadDependent('strategic_impulse_line_id');
                if (this.state.values.strategic_impulse_line_id) await this.loadDependent('action_focus_id');
                
                if (this.state.values.state_id) await this.loadDependent('municipality_id');
                if (this.state.values.municipality_id) await this.loadDependent('parish_id');
                
            } catch (error) {
                console.error("Error loading native data:", error);
                this.state.error = "Error al cargar la información básica del proyecto.";
            } finally {
                this.state.loading = false;
            }
        }

        async loadDependent(fieldName) {
            let model, domain, targetOptionList;
            
            if (fieldName === 'historic_alignment_axis_id') {
                model = 'cenipa.plan.historic_axis';
                domain = [['transformation_id', '=', parseInt(this.state.values.transformation_id)]];
                targetOptionList = 'axes';
            } else if (fieldName === 'strategic_impulse_line_id') {
                model = 'cenipa.plan.strategic_line';
                domain = [['historic_axis_id', '=', parseInt(this.state.values.historic_alignment_axis_id)]];
                targetOptionList = 'lines';
            } else if (fieldName === 'action_focus_id') {
                model = 'cenipa.plan.action_focus';
                domain = [['strategic_line_id', '=', parseInt(this.state.values.strategic_impulse_line_id)]];
                targetOptionList = 'focuses';
            } else if (fieldName === 'municipality_id') {
                model = 'res.country.municipality';
                domain = [['state_id', '=', parseInt(this.state.values.state_id)]];
                targetOptionList = 'municipalities';
            } else if (fieldName === 'parish_id') {
                model = 'res.country.parish';
                domain = [['municipality_id', '=', parseInt(this.state.values.municipality_id)]];
                targetOptionList = 'parishes';
            }
            
            if (model) {
                this.state.options[targetOptionList] = await ajax.rpc('/project/native/options', { model: model, domain: domain });
            }
        }

        async onChangeField(ev, fieldName) {
            const val = ev.target.value;
            this.state.values[fieldName] = val;
            
            if (fieldName === 'transformation_id') {
                this.state.values.historic_alignment_axis_id = '';
                this.state.values.strategic_impulse_line_id = '';
                this.state.values.action_focus_id = '';
                this.state.options.axes = [];
                this.state.options.lines = [];
                this.state.options.focuses = [];
                if (val) await this.loadDependent('historic_alignment_axis_id');
            } else if (fieldName === 'historic_alignment_axis_id') {
                this.state.values.strategic_impulse_line_id = '';
                this.state.values.action_focus_id = '';
                this.state.options.lines = [];
                this.state.options.focuses = [];
                if (val) await this.loadDependent('strategic_impulse_line_id');
            } else if (fieldName === 'strategic_impulse_line_id') {
                this.state.values.action_focus_id = '';
                this.state.options.focuses = [];
                if (val) await this.loadDependent('action_focus_id');
            } else if (fieldName === 'state_id') {
                this.state.values.municipality_id = '';
                this.state.values.parish_id = '';
                this.state.options.municipalities = [];
                this.state.options.parishes = [];
                if (val) await this.loadDependent('municipality_id');
            } else if (fieldName === 'municipality_id') {
                this.state.values.parish_id = '';
                this.state.options.parishes = [];
                if (val) await this.loadDependent('parish_id');
            }
        }

        formatErrorMessage(err) {
            if (!err) return "Error en la operación.";
            if (typeof err === 'string') return err;
            if (err.data && err.data.message) {
                if (typeof err.data.message === 'string') return err.data.message;
                if (err.data.message.message && typeof err.data.message.message === 'string') return err.data.message.message;
            }
            if (err.message && typeof err.message === 'string') return err.message;
            if (err.error && err.error.data && err.error.data.message) {
                return err.error.data.message;
            }
            try {
                return JSON.stringify(err);
            } catch (e) {
                return String(err);
            }
        }

        formatOption(name, maxLen = 105) {
            if (!name) return '';
            if (name.length <= maxLen) return name;
            return name.substring(0, maxLen - 3) + '...';
        }

        getSelectedText(listName, valueId) {
            if (!valueId || !this.state.options[listName]) return '';
            const found = this.state.options[listName].find(opt => String(opt.id) === String(valueId));
            return found ? found.name : '';
        }

        hasValidAmount(amount) {
            if (amount === undefined || amount === null || amount === '') return false;
            const val = parseFloat(String(amount).replace(',', '.').trim());
            return !isNaN(val) && val > 0;
        }

        getEffectiveRate() {
            const rawRate = parseFloat(this.state.values && this.state.values.exchange_rate);
            if (rawRate && rawRate > 1.0 && rawRate < 100000.0) {
                return rawRate;
            }
            const bcvRate = parseFloat(this.state.current_bcv_rate || this.state.currentRate);
            if (bcvRate && bcvRate > 1.0 && bcvRate < 100000.0) {
                return bcvRate;
            }
            return rawRate || bcvRate || 1.0;
        }

        formatVesAmount(amount) {
            const num = parseFloat(String(amount).replace(',', '.').trim()) || 0;
            const rate = this.getEffectiveRate();
            return (num * rate).toLocaleString('es-VE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        }

        getFormattedRate() {
            const rate = this.getEffectiveRate();
            return rate.toLocaleString('es-VE', { minimumFractionDigits: 2, maximumFractionDigits: 4 });
        }

        parseFloat(val) {
            if (val === undefined || val === null || val === '') return 0;
            const num = parseFloat(String(val).replace(',', '.').trim());
            return isNaN(num) ? 0 : num;
        }

        String(val) {
            return '' + (val !== undefined && val !== null ? val : '');
        }

        async submitNativeData() {
            this.state.saving = true;
            this.state.successMessage = null;
            this.state.error = null;
            
            try {
                const payload = JSON.parse(JSON.stringify(this.state.values));
                const result = await ajax.rpc('/project/native/submit', {
                    project_id: this.props.projectId,
                    data: payload
                });
                
                if (result.success) {
                    this.state.successMessage = "¡Información básica guardada exitosamente!";
                    setTimeout(() => { this.state.successMessage = null; }, 3000);
                } else {
                    this.state.error = "Error al guardar la información.";
                }
            } catch (error) {
                console.error("Error saving native data:", error);
                this.state.error = formatErrorMessage(error);
            } finally {
                this.state.saving = false;
            }
        }
    }

    NativeProjectData.template = xml`
        <div class="native-project-data custom-glass-card shadow-lg rounded-xl p-5 mb-4 border-0">
            <div class="form-header mb-4 border-bottom pb-3">
                <h4 class="text-primary font-weight-bold d-flex align-items-center">
                    <div class="icon-circle bg-primary-light mr-3" style="width: 35px; height: 35px; min-width: 35px;">
                        <i class="fa fa-info text-primary"></i>
                    </div>
                    Información Básica Universal
                </h4>
            </div>
            
            <div t-if="state.loading" class="text-center p-3">
                <div class="spinner-border text-primary" role="status"></div>
            </div>
            
            <div t-if="!state.loading">
                <div t-if="state.error" class="alert custom-alert-danger"><t t-esc="state.error"/></div>
                
                <h5 class="text-secondary font-weight-bold mb-3 mt-2 border-bottom pb-2">Datos Financieros y Tiempo</h5>
                <div class="row">
                    <div class="col-md-6 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Fecha de inicio del proyecto</label>
                        <input type="date" class="form-control custom-input" t-model="state.values.start_date" />
                    </div>
                    <div class="col-md-6 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Fuentes de Financiamiento</label>
                        <select class="form-control custom-select-input" t-att-value="state.values.funding_source" t-on-change="(ev) => this.onChangeField(ev, 'funding_source')">
                            <option value="">Seleccione...</option>
                            <option value="publico" t-att-selected="state.values.funding_source == 'publico' ? 'selected' : undefined">Público</option>
                            <option value="privado" t-att-selected="state.values.funding_source == 'privado' ? 'selected' : undefined">Privado</option>
                            <option value="comunal" t-att-selected="state.values.funding_source == 'comunal' ? 'selected' : undefined">Comunal</option>
                            <option value="mixto" t-att-selected="state.values.funding_source == 'mixto' ? 'selected' : undefined">Mixto</option>
                        </select>
                    </div>
                    <div class="col-md-6 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Moneda de Presupuesto</label>
                        <select class="form-control custom-select-input" t-att-value="state.values.currency_id" t-on-change="(ev) => this.onChangeField(ev, 'currency_id')">
                            <option value="">Seleccione...</option>
                            <t t-foreach="state.options.currencies" t-as="opt" t-key="opt.id">
                                <option t-att-value="opt.id" t-att-selected="state.values.currency_id == opt.id ? 'selected' : undefined"><t t-esc="opt.name"/></option>
                            </t>
                        </select>
                    </div>
                    <div class="col-md-6 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Monto total ($ USD)</label>
                        <div class="input-group">
                            <div class="input-group-prepend">
                                <span class="input-group-text font-weight-bold text-success">$</span>
                            </div>
                            <input type="number" step="0.01" class="form-control custom-input" t-model="state.values.total_amount_current_year" placeholder="0.00" />
                        </div>
                        <div t-if="hasValidAmount(state.values.total_amount_current_year)" class="mt-2 p-2 bg-light rounded border text-muted small">
                            <i class="fa fa-calculator text-primary mr-1"></i>
                            <strong>Contravalor estimado: </strong>
                            <span class="text-success font-weight-bold ml-1">
                                Bs. <t t-esc="formatVesAmount(state.values.total_amount_current_year)"/>
                            </span>
                            <span class="text-muted ml-1" style="font-size: 0.85em;">
                                (Tasa BCV: <t t-esc="getFormattedRate()"/> Bs/$)
                            </span>
                        </div>
                    </div>
                </div>

                <h5 class="text-secondary font-weight-bold mb-3 mt-4 border-bottom pb-2">Plan de la Patria (7T)</h5>
                <div class="row">
                    <div class="col-12 col-lg-6 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Transformación (7T)</label>
                        <select class="form-control custom-select-input" t-att-value="state.values.transformation_id" t-on-change="(ev) => this.onChangeField(ev, 'transformation_id')">
                            <option value="">Seleccione...</option>
                            <t t-foreach="state.options.transformations" t-as="opt" t-key="opt.id">
                                <option t-att-value="opt.id" t-att-title="opt.name" t-att-selected="state.values.transformation_id == opt.id ? 'selected' : undefined"><t t-esc="formatOption(opt.name, 105)"/></option>
                            </t>
                        </select>
                        <div t-if="getSelectedText('transformations', state.values.transformation_id)" class="selected-detail-card mt-2 p-2 px-3">
                            <div class="d-flex align-items-start">
                                <i class="fa fa-flag text-primary mt-1 mr-2 flex-shrink-0"></i>
                                <div class="small text-dark" style="line-height: 1.45;">
                                    <strong class="text-primary d-block mb-1">Transformación Seleccionada:</strong>
                                    <t t-esc="getSelectedText('transformations', state.values.transformation_id)"/>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-12 col-lg-6 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Eje de Alineación Histórica</label>
                        <select class="form-control custom-select-input" t-att-value="state.values.historic_alignment_axis_id" t-on-change="(ev) => this.onChangeField(ev, 'historic_alignment_axis_id')" t-att-disabled="!state.values.transformation_id">
                            <option value="">Seleccione...</option>
                            <t t-foreach="state.options.axes" t-as="opt" t-key="opt.id">
                                <option t-att-value="opt.id" t-att-title="opt.name" t-att-selected="state.values.historic_alignment_axis_id == opt.id ? 'selected' : undefined"><t t-esc="formatOption(opt.name, 105)"/></option>
                            </t>
                        </select>
                        <div t-if="getSelectedText('axes', state.values.historic_alignment_axis_id)" class="selected-detail-card mt-2 p-2 px-3">
                            <div class="d-flex align-items-start">
                                <i class="fa fa-compass text-info mt-1 mr-2 flex-shrink-0"></i>
                                <div class="small text-dark" style="line-height: 1.45;">
                                    <strong class="text-info d-block mb-1">Eje Histórico Seleccionado:</strong>
                                    <t t-esc="getSelectedText('axes', state.values.historic_alignment_axis_id)"/>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-12 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Línea de Impulso Estratégica</label>
                        <select class="form-control custom-select-input" t-att-value="state.values.strategic_impulse_line_id" t-on-change="(ev) => this.onChangeField(ev, 'strategic_impulse_line_id')" t-att-disabled="!state.values.historic_alignment_axis_id">
                            <option value="">Seleccione...</option>
                            <t t-foreach="state.options.lines" t-as="opt" t-key="opt.id">
                                <option t-att-value="opt.id" t-att-title="opt.name" t-att-selected="state.values.strategic_impulse_line_id == opt.id ? 'selected' : undefined"><t t-esc="formatOption(opt.name, 105)"/></option>
                            </t>
                        </select>
                        <div t-if="getSelectedText('lines', state.values.strategic_impulse_line_id)" class="selected-detail-card mt-2 p-2 px-3">
                            <div class="d-flex align-items-start">
                                <i class="fa fa-bullseye text-warning mt-1 mr-2 flex-shrink-0"></i>
                                <div class="small text-dark" style="line-height: 1.45;">
                                    <strong class="text-warning d-block mb-1" style="color: #d97706 !important;">Línea Estratégica Seleccionada:</strong>
                                    <t t-esc="getSelectedText('lines', state.values.strategic_impulse_line_id)"/>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-12 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Foco de Acción</label>
                        <select class="form-control custom-select-input" t-att-value="state.values.action_focus_id" t-on-change="(ev) => this.onChangeField(ev, 'action_focus_id')" t-att-disabled="!state.values.strategic_impulse_line_id">
                            <option value="">Seleccione...</option>
                            <t t-foreach="state.options.focuses" t-as="opt" t-key="opt.id">
                                <option t-att-value="opt.id" t-att-title="opt.name" t-att-selected="state.values.action_focus_id == opt.id ? 'selected' : undefined"><t t-esc="formatOption(opt.name, 105)"/></option>
                            </t>
                        </select>
                        <div t-if="getSelectedText('focuses', state.values.action_focus_id)" class="selected-detail-card mt-2 p-2 px-3">
                            <div class="d-flex align-items-start">
                                <i class="fa fa-check-circle text-success mt-1 mr-2 flex-shrink-0"></i>
                                <div class="small text-dark" style="line-height: 1.45;">
                                    <strong class="text-success d-block mb-1">Foco de Acción Seleccionado:</strong>
                                    <t t-esc="getSelectedText('focuses', state.values.action_focus_id)"/>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <h5 class="text-secondary font-weight-bold mb-3 mt-4 border-bottom pb-2">Localización Geográfica</h5>
                <div class="row">
                    <div class="col-md-4 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Estado</label>
                        <select class="form-control custom-select-input" t-att-value="state.values.state_id" t-on-change="(ev) => this.onChangeField(ev, 'state_id')">
                            <option value="">Seleccione...</option>
                            <t t-foreach="state.options.states" t-as="opt" t-key="opt.id">
                                <option t-att-value="opt.id" t-att-selected="state.values.state_id == opt.id ? 'selected' : undefined"><t t-esc="opt.name"/></option>
                            </t>
                        </select>
                    </div>
                    <div class="col-md-4 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Municipio</label>
                        <select class="form-control custom-select-input" t-att-value="state.values.municipality_id" t-on-change="(ev) => this.onChangeField(ev, 'municipality_id')" t-att-disabled="!state.values.state_id">
                            <option value="">Seleccione...</option>
                            <t t-foreach="state.options.municipalities" t-as="opt" t-key="opt.id">
                                <option t-att-value="opt.id" t-att-selected="state.values.municipality_id == opt.id ? 'selected' : undefined"><t t-esc="opt.name"/></option>
                            </t>
                        </select>
                    </div>
                    <div class="col-md-4 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Parroquia</label>
                        <select class="form-control custom-select-input" t-att-value="state.values.parish_id" t-on-change="(ev) => this.onChangeField(ev, 'parish_id')" t-att-disabled="!state.values.municipality_id">
                            <option value="">Seleccione...</option>
                            <t t-foreach="state.options.parishes" t-as="opt" t-key="opt.id">
                                <option t-att-value="opt.id" t-att-selected="state.values.parish_id == opt.id ? 'selected' : undefined"><t t-esc="opt.name"/></option>
                            </t>
                        </select>
                    </div>
                </div>

                <h5 class="text-secondary font-weight-bold mb-3 mt-4 border-bottom pb-2">Localización Comunal</h5>
                <div class="row">
                    <div class="col-md-6 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Código de la Comuna</label>
                        <input type="text" class="form-control custom-input" t-model="state.values.commune_code" placeholder="Ej. COM-123" />
                    </div>
                    <div class="col-md-6 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Nombre de la Comuna</label>
                        <input type="text" class="form-control custom-input" t-model="state.values.commune_name" placeholder="Ej. Vencedores de la Patria" />
                    </div>
                    <div class="col-12 form-group mb-3">
                        <label class="font-weight-bold small text-muted">Ubicación Comunal</label>
                        <textarea class="form-control custom-input" rows="2" t-model="state.values.commune_location" placeholder="Detalles específicos..."></textarea>
                    </div>
                </div>

                <h5 class="text-secondary font-weight-bold mb-3 mt-4 border-bottom pb-2">Equipo de Proyecto</h5>
                <div class="row mb-2">
                    <div class="col-12">
                        <div class="table-responsive bg-white rounded-lg shadow-sm border p-2">
                            <table class="table table-borderless table-hover mb-0">
                                <thead class="thead-light">
                                    <tr>
                                        <th class="text-uppercase font-weight-bold text-muted small pb-3">Nombre</th>
                                        <th class="text-uppercase font-weight-bold text-muted small pb-3">Rol</th>
                                        <th class="text-uppercase font-weight-bold text-muted small pb-3">Correo</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <t t-foreach="state.values.participants" t-as="p" t-key="p_index">
                                        <tr class="border-bottom">
                                            <td class="align-middle">
                                                <i class="fa fa-user-circle mr-2 text-muted"></i>
                                                <span class="font-weight-bold text-dark"><t t-esc="p.name"/></span>
                                            </td>
                                            <td class="align-middle">
                                                <span t-if="p.is_leader" class="badge badge-warning text-dark px-2 py-1"><i class="fa fa-star mr-1"></i> Líder</span>
                                                <span t-else="" class="badge badge-light text-secondary border px-2 py-1">Participante</span>
                                            </td>
                                            <td class="text-muted align-middle"><t t-esc="p.email"/></td>
                                        </tr>
                                    </t>
                                    <tr t-if="!state.values.participants or state.values.participants.length === 0">
                                        <td colspan="3" class="text-center text-muted py-4">
                                            <i class="fa fa-users fa-2x mb-2 d-block text-light"></i>
                                            No hay participantes registrados en el sistema.
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <div class="form-actions mt-5 pt-4 border-top d-flex align-items-center">
                    <button type="button" class="btn btn-primary custom-btn-submit px-4 shadow-sm" t-on-click="submitNativeData" t-att-disabled="state.saving">
                        <i class="fa fa-save mr-2" t-if="!state.saving"></i>
                        <i class="fa fa-spinner fa-spin mr-2" t-if="state.saving"></i>
                        <t t-esc="state.saving ? 'Guardando...' : 'Guardar Información Básica'"/>
                    </button>
                    <div t-if="state.successMessage" class="success-message-anim ml-3 text-success font-weight-bold d-flex align-items-center">
                        <i class="fa fa-check text-success mr-1"></i> <t t-esc="state.successMessage"/>
                    </div>
                </div>
            </div>
        </div>
    `;

    DynamicProjectForm.template = xml`
        <div class="dynamic-project-form" t-attf-class="{{ props.isModal ? 'p-3' : 'custom-glass-card shadow-lg rounded-xl p-5 mt-4 mb-4 border-0' }}">
            <div class="form-header mb-4 border-bottom pb-3">
                <h3 class="text-primary font-weight-bold d-flex align-items-center">
                    <div class="icon-circle bg-primary-light mr-3">
                        <i class="fa fa-wpforms text-primary"></i>
                    </div>
                    <t t-esc="state.phaseName"/>
                </h3>
            </div>

            <!-- Selector de Fases / Barra de Navegación Continua -->
            <div t-if="state.phasesStatus and state.phasesStatus.length > 1" class="phase-navigation-bar mb-4 p-3 bg-light rounded border shadow-sm">
                <div class="d-flex align-items-center justify-content-between mb-2">
                    <span class="text-uppercase font-weight-bold text-muted small">
                        <i class="fa fa-tasks mr-1"></i> Fases del Proyecto:
                    </span>
                    <span t-if="state.continuousMode" class="badge badge-info font-weight-normal py-1 px-2">
                        <i class="fa fa-bolt mr-1"></i> Entrega Continua Habilitada
                    </span>
                </div>
                <div class="d-flex flex-wrap" style="gap: 8px;">
                    <t t-foreach="state.phasesStatus" t-as="phaseItem" t-key="phaseItem.id">
                        <button type="button"
                                t-attf-class="btn btn-sm d-flex align-items-center py-2 px-3 #{phaseItem.id === state.selectedPhaseId ? 'btn-primary shadow-sm font-weight-bold' : 'btn-outline-secondary bg-white'}"
                                t-on-click="() => this.switchPhase(phaseItem.id)">
                            <span><t t-esc="phaseItem.name"/></span>
                            <t t-if="phaseItem.state === 'approved'">
                                <span class="badge badge-success ml-2" title="Aprobado"><i class="fa fa-check"></i></span>
                            </t>
                            <t t-elif="phaseItem.state === 'delivered'">
                                <span class="badge badge-info ml-2" title="Entregado (En Revisión)"><i class="fa fa-clock-o"></i></span>
                            </t>
                            <t t-elif="phaseItem.state === 'needs_modification'">
                                <span class="badge badge-warning ml-2 text-dark" title="Requiere Modificación"><i class="fa fa-exclamation-triangle"></i></span>
                            </t>
                            <t t-elif="phaseItem.state === 'draft'">
                                <span class="badge badge-light text-muted ml-2 border" title="Borrador / Sin Entregar"><i class="fa fa-pencil"></i></span>
                            </t>
                        </button>
                    </t>
                </div>
            </div>
            
            <div t-if="state.loading" class="text-center p-5 loading-container">
                <div class="spinner-grow text-primary mb-3" role="status"></div>
                <h5 class="text-muted font-weight-normal">Cargando formulario...</h5>
            </div>
            
            <div t-if="state.error" class="alert custom-alert-danger shadow-sm border-0 d-flex align-items-center">
                <i class="fa fa-exclamation-triangle fa-2x mr-3"></i> 
                <span class="font-weight-bold"><t t-esc="state.error"/></span>
            </div>

            <form t-if="!state.loading">
                <div t-if="state.schema.length === 0" class="alert custom-alert-info shadow-sm border-0">
                    <i class="fa fa-info-circle mr-2"></i> No hay campos configurados para esta fase en la plantilla del curso.
                </div>
                
                <!-- Delivered (En Revisión) -->
                <div t-if="state.deliverableState === 'delivered'" class="alert alert-info shadow-sm border-0 d-flex align-items-center mb-4" style="background-color: #e8f4f8; color: #0c5460; border-left: 5px solid #17a2b8 !important;">
                    <i class="fa fa-clock-o fa-2x mr-3"></i>
                    <div>
                        <strong>Fase Entregada (En Revisión):</strong> Este formulario ya fue enviado formalmente y se encuentra en espera de revisión por el tutor.
                        <span t-if="state.continuousMode" class="d-block text-info mt-1 font-weight-bold">
                            <i class="fa fa-arrow-circle-right mr-1"></i> Puedes continuar cargando y entregando las demás fases del proyecto arriba.
                        </span>
                    </div>
                </div>

                <!-- Approved -->
                <div t-if="state.deliverableState === 'approved'" class="alert alert-success shadow-sm border-0 d-flex align-items-center mb-4">
                    <i class="fa fa-check-circle fa-2x mr-3"></i>
                    <div>
                        <strong>Fase Aprobada:</strong> ¡Felicidades! Tu tutor ha aprobado todos los criterios de esta fase.
                    </div>
                </div>

                <!-- Needs Modification -->
                <div t-if="state.deliverableState === 'needs_modification'" class="alert alert-danger shadow-sm border-0 d-flex align-items-center mb-4" style="background-color: #fff3cd; color: #856404; border-left: 5px solid #ffc107 !important;">
                    <i class="fa fa-pencil-square-o fa-2x mr-3"></i>
                    <div>
                        <strong>Requiere Modificaciones:</strong> El tutor ha revisado tu entrega. Por favor, corrige los campos marcados según las observaciones y vuelve a guardar el formulario.
                    </div>
                </div>

                <!-- Rejected -->
                <div t-if="state.deliverableState === 'rejected'" class="alert alert-danger shadow-sm border-0 d-flex align-items-center mb-4">
                    <i class="fa fa-times-circle fa-2x mr-3"></i>
                    <div>
                        <strong>Fase Reprobada:</strong> Lamentablemente esta fase no cumplió con los requisitos exigidos y ha sido reprobada por el tutor.
                    </div>
                </div>

                <t t-if="tabs.length > 1">
                    <ul class="nav nav-tabs custom-nav-tabs mb-4 border-bottom-0">
                        <t t-foreach="tabs" t-as="tabName" t-key="tabName">
                            <li class="nav-item">
                                <a class="nav-link custom-nav-link font-weight-bold" 
                                   t-att-class="state.activeTab === tabName ? 'active' : ''"
                                   href="#"
                                   t-on-click="() => this.setTab(tabName)">
                                    <t t-esc="tabName"/>
                                </a>
                            </li>
                        </t>
                    </ul>
                </t>

                <div class="tab-content custom-tab-content pt-2">
                    <div class="row">
                        <t t-foreach="fieldsByTab[state.activeTab] || []" t-as="field" t-key="field.id">
                        <div t-attf-class="form-group mb-4 {{ field.type === 'composite' || field.type === 'text' ? 'col-12' : 'col-md-6' }}">
                            <label t-att-for="'field_' + field.id" class="font-weight-bold text-dark custom-label">
                                <t t-esc="field.name"/>
                                <span t-if="field.required" class="text-danger ml-1" title="Obligatorio">*</span>
                                <t t-if="field.type !== 'composite' and state.showFeedback">
                                    <t t-if="state.feedback[field.id] and state.feedback[field.id].is_approved">
                                        <i class="fa fa-check-circle text-success ml-2" title="Aprobado"></i>
                                    </t>
                                    <t t-if="state.feedback[field.id] and !state.feedback[field.id].is_approved">
                                        <i class="fa fa-exclamation-circle text-danger ml-2" title="A Corregir"></i>
                                    </t>
                                </t>
                            </label>

                            <!-- Char -->
                            <t t-if="field.type === 'char'">
                                <input type="text" class="form-control custom-input"
                                       t-att-id="'field_' + field.id"
                                       t-att-required="field.required ? 'required' : undefined"
                                       t-att-disabled="state.isReadonly"
                                       t-att-value="state.values[field.id] !== undefined ? state.values[field.id] : ''"
                                       t-on-input="(ev) => this.onSimpleFieldChange(ev, field.id)"
                                       placeholder="Escribe aquí..." />
                            </t>

                            <!-- Date -->
                            <t t-if="field.type === 'date'">
                                <div t-attf-class="{{ field.is_computed ? 'input-group' : '' }}">
                                    <input type="date" class="form-control custom-input"
                                           t-att-id="'field_' + field.id"
                                           t-att-required="field.required ? 'required' : undefined"
                                           t-att-disabled="state.isReadonly || field.is_computed"
                                           t-att-value="state.values[field.id] !== undefined ? state.values[field.id] : ''"
                                           t-on-input="(ev) => this.onSimpleFieldChange(ev, field.id)" />
                                    <t t-if="field.is_computed">
                                        <div class="input-group-append">
                                            <span class="input-group-text bg-light text-primary font-weight-bold small" title="Calculado automáticamente con la fecha de la última carga/actualización de información">
                                                <i class="fa fa-calendar-check-o mr-1"></i> Auto (Última Carga)
                                            </span>
                                        </div>
                                    </t>
                                </div>
                            </t>

                            <!-- Text -->
                            <t t-if="field.type === 'text'">
                                <textarea class="form-control custom-input" rows="4"
                                          t-att-id="'field_' + field.id"
                                          t-att-required="field.required ? 'required' : undefined"
                                          t-att-disabled="state.isReadonly"
                                          t-on-input="(ev) => this.onSimpleFieldChange(ev, field.id)"
                                          placeholder="Detalla aquí la información..."><t t-esc="state.values[field.id] !== undefined ? state.values[field.id] : ''"/></textarea>
                            </t>

                            <!-- Integer/Float -->
                            <t t-if="field.type === 'integer' or field.type === 'float'">
                                <input type="number" class="form-control custom-input"
                                       t-att-step="field.type === 'float' ? '0.01' : '1'"
                                       t-att-id="'field_' + field.id"
                                       t-att-required="field.required ? 'required' : undefined"
                                       t-att-disabled="state.isReadonly"
                                       t-att-value="state.values[field.id] !== undefined ? state.values[field.id] : ''"
                                       t-on-input="(ev) => this.onSimpleFieldChange(ev, field.id)"
                                       placeholder="0" />
                            </t>

                            <!-- Computed Sum Table -->
                            <t t-if="field.type === 'computed_sum_table'">
                                <div class="input-group">
                                    <div class="input-group-prepend">
                                        <span class="input-group-text font-weight-bold text-success">$</span>
                                    </div>
                                    <input type="text" class="form-control custom-input font-weight-bold text-success"
                                           t-att-id="'field_' + field.id"
                                           disabled="1"
                                           t-att-value="state.sumTableFormatted[field.id] || '0.00'" />
                                </div>
                                <div t-if="state.sumTableHasValue[field.id]" class="mt-2 p-2 bg-light rounded border small">
                                    <i class="fa fa-calculator text-primary mr-1"></i>
                                    <strong>Contravalor estimado: </strong>
                                    <span class="text-success font-weight-bold ml-1">
                                        Bs. <t t-esc="state.sumTableVes[field.id] || '0.00'"/>
                                    </span>
                                    <span class="text-muted ml-1" style="font-size: 0.85em;">
                                        (Tasa BCV: <t t-esc="state.formattedBcvRate"/> Bs/$)
                                    </span>
                                </div>
                            </t>

                            <!-- Selection -->
                            <t t-if="field.type === 'selection'">
                                <select class="form-control custom-select-input"
                                        t-att-id="'field_' + field.id"
                                        t-att-required="field.required ? 'required' : undefined"
                                        t-att-disabled="state.isReadonly"
                                        t-att-value="state.values[field.id] !== undefined ? state.values[field.id] : ''"
                                        t-on-change="(ev) => this.onSimpleFieldChange(ev, field.id)">
                                    <option value="">Seleccione una opción...</option>
                                    <t t-foreach="field.options" t-as="opt" t-key="opt.id">
                                        <option t-att-value="opt.id" t-att-selected="state.values[field.id] == opt.id ? 'selected' : undefined">
                                            <t t-esc="opt.name"/>
                                        </option>
                                    </t>
                                </select>
                            </t>

                            <!-- Tutor Comment for Simple Fields -->
                            <t t-if="field.type !== 'composite' and state.showFeedback and state.feedback[field.id] and !state.feedback[field.id].is_approved and state.feedback[field.id].tutor_comment">
                                <div class="mt-2 text-danger small font-weight-bold">
                                    <i class="fa fa-commenting-o mr-1"></i> <strong>Corrección:</strong> <t t-esc="state.feedback[field.id].tutor_comment"/>
                                </div>
                            </t>

                            <!-- Composite Table -->
                            <t t-if="field.type === 'composite'">
                                <div class="composite-table-wrapper table-responsive shadow-sm rounded-lg border">
                                    <table class="table table-hover table-borderless custom-table mb-0" style="min-width: 800px;">
                                        <thead class="bg-primary text-white">
                                            <tr>
                                                <t t-foreach="field.columns" t-as="col" t-key="col.id">
                                                    <th t-if="!col.is_hidden" class="font-weight-bold align-middle"><t t-esc="col.name"/></th>
                                                </t>
                                                <th style="width: 60px;" class="text-center align-middle"><i class="fa fa-cogs"></i></th>
                                            </tr>
                                        </thead>
                                        <tbody class="bg-white">
                                            <t t-if="!state.compositeValues[field.id] || state.compositeValues[field.id].length === 0">
                                                <tr>
                                                    <td t-att-colspan="field.columns.length + 1" class="text-center text-muted py-5 empty-table-cell">
                                                        <i class="fa fa-folder-open-o fa-3x mb-3 text-light-muted"></i>
                                                        <h5 class="font-weight-normal text-secondary">Aún no hay registros en esta tabla</h5>
                                                        <p class="small text-muted mb-0">Haz clic en "Agregar Fila" para comenzar a cargar datos.</p>
                                                    </td>
                                                </tr>
                                            </t>
                                            <t t-else="">
                                                <t t-foreach="state.compositeValues[field.id]" t-as="row" t-key="row_index">
                                                    <tr class="composite-row-anim" t-att-class="state.showFeedback and state.compositeFeedback[field.id] and state.compositeFeedback[field.id][row_index] and !state.compositeFeedback[field.id][row_index].is_approved ? 'table-danger' : (state.showFeedback and state.compositeFeedback[field.id] and state.compositeFeedback[field.id][row_index] and state.compositeFeedback[field.id][row_index].is_approved ? 'table-success' : '')">
                                                        <t t-foreach="field.columns" t-as="col" t-key="col.id">
                                                            <td t-if="!col.is_hidden" class="align-middle p-2">
                                                                <t t-if="col.is_computed">
                                                                    <div class="text-right font-weight-bold text-success py-1 px-2" style="font-size: 0.95rem;">
                                                                        <t t-esc="(row.cells and (row.cells[col.id] || row.cells[String(col.id)])) || '0.00'"/>
                                                                    </div>
                                                                </t>
                                                                <t t-if="!col.is_computed and (col.type === 'char' or col.type === 'integer' or col.type === 'float')">
                                                                    <input t-att-type="col.type === 'char' ? 'text' : 'number'"
                                                                           t-att-step="col.type === 'float' ? 'any' : (col.type === 'integer' ? '1' : undefined)"
                                                                           class="form-control form-control-sm border-0 bg-transparent composite-input"
                                                                           t-att-placeholder="col.name"
                                                                           t-att-disabled="state.isReadonly"
                                                                           t-att-value="getCellValue(row, col.id)"
                                                                           t-on-input="(ev) => this.onCompositeCellInput(ev, field.id, row, col)"/>
                                                                </t>
                                                                <t t-if="col.type === 'selection'">
                                                                    <select class="form-control form-control-sm border-0 bg-transparent composite-input"
                                                                            t-att-disabled="state.isReadonly"
                                                                            t-model="row.cells[col.id]"
                                                                            t-on-change="(ev) => this.onCompositeCellInput(ev, field.id, row, col)">
                                                                        <option value="">...</option>
                                                                        <t t-foreach="col.options" t-as="opt" t-key="opt.id">
                                                                            <option t-att-value="opt.id"><t t-esc="opt.name"/></option>
                                                                        </t>
                                                                    </select>
                                                                </t>
                                                                <t t-if="col.type === 'correlative_selection'">
                                                                    <select class="form-control form-control-sm border-0 bg-transparent composite-input"
                                                                            t-att-disabled="state.isReadonly"
                                                                            t-model="row.cells[col.id]"
                                                                            t-on-change="(ev) => this.onCompositeCellInput(ev, field.id, row, col)">
                                                                        <option value="">...</option>
                                                                        <t t-foreach="getCorrelativeOptions(col)" t-as="opt" t-key="opt.id">
                                                                            <option t-att-value="opt.id"><t t-esc="opt.name"/></option>
                                                                        </t>
                                                                    </select>
                                                                </t>
                                                                <t t-if="col.type === 'auto_sequence'">
                                                                    <input type="text"
                                                                           class="form-control form-control-sm border-0 bg-transparent composite-input font-weight-bold text-muted"
                                                                           disabled="1"
                                                                           t-att-value="getCellValue(row, col.id)"/>
                                                                </t>
                                                                <t t-if="col.type === 'many2one'">
                                                                    <div class="d-flex align-items-center w-100">
                                                                        <select class="form-control form-control-sm border-0 bg-transparent composite-input flex-grow-1"
                                                                                t-att-disabled="state.isReadonly"
                                                                                t-model="row.cells[col.id]"
                                                                                t-on-change="(ev) => this.onMany2oneChange(ev, col, row, field.id)">
                                                                            <option value="">...</option>
                                                                            <t t-foreach="getMany2oneOptions(col, row)" t-as="opt" t-key="opt.id">
                                                                                <option t-att-value="opt.id"><t t-esc="opt.name"/></option>
                                                                            </t>
                                                                        </select>
                                                                        <button t-if="col.allow_quick_create and !state.isReadonly" type="button" class="btn btn-sm btn-link text-primary ml-1 p-0" title="Crear Nuevo" t-on-click="() => this.openQuickCreate(col, row, field.id)">
                                                                            <i class="fa fa-plus-circle fa-lg"></i>
                                                                        </button>
                                                                    </div>
                                                                </t>
                                                                <t t-if="col.type === 'related'">
                                                                    <input type="text"
                                                                           class="form-control form-control-sm border-0 bg-transparent composite-input font-weight-bold text-muted"
                                                                           disabled="1"
                                                                           t-att-value="getCellValue(row, col.id)"/>
                                                                </t>
                                                            </td>
                                                        </t>
                                                        <td class="text-center align-middle p-2">
                                                            <button t-if="!state.isReadonly" type="button" class="btn btn-sm btn-light text-danger btn-delete-row shadow-sm" t-on-click="() => this.removeRow(field.id, row_index)" title="Eliminar fila">
                                                                <i class="fa fa-trash"></i>
                                                            </button>
                                                            <t t-if="state.showFeedback and state.compositeFeedback[field.id] and state.compositeFeedback[field.id][row_index]">
                                                                <i t-if="state.compositeFeedback[field.id][row_index].is_approved" class="fa fa-check-circle text-success" title="Fila Aprobada"></i>
                                                                <i t-if="!state.compositeFeedback[field.id][row_index].is_approved" class="fa fa-exclamation-circle text-danger" title="Fila a Corregir"></i>
                                                            </t>
                                                        </td>
                                                    </tr>
                                                    <tr t-if="state.showFeedback and state.compositeFeedback[field.id] and state.compositeFeedback[field.id][row_index] and !state.compositeFeedback[field.id][row_index].is_approved and state.compositeFeedback[field.id][row_index].tutor_comment">
                                                        <td t-att-colspan="field.columns.length + 1" class="p-2 border-top-0 border-bottom bg-white">
                                                            <div class="alert alert-danger m-0 p-2 border-danger shadow-sm" style="font-size: 0.85rem; border-left: 4px solid #dc3545 !important;">
                                                                <i class="fa fa-commenting-o mr-1 text-danger"></i> <strong>Corrección (Fila <t t-esc="row_index + 1"/>):</strong> <t t-esc="state.compositeFeedback[field.id][row_index].tutor_comment"/>
                                                            </div>
                                                        </td>
                                                    </tr>
                                                </t>
                                            </t>
                                        </tbody>
                                        <tfoot class="bg-light border-top">
                                            <!-- Fila de Totales por Columna -->
                                            <tr t-if="field.has_numeric_columns and state.compositeValues[field.id] and state.compositeValues[field.id].length > 0" class="bg-white border-bottom font-weight-bold">
                                                <t t-foreach="field.columns" t-as="col" t-key="col.id">
                                                    <td class="p-2 align-middle" t-att-class="col_index === 0 ? 'text-left' : 'text-right'">
                                                        <t t-if="col_index === 0 and !col.is_numeric">
                                                            <span class="text-dark font-weight-bold">TOTAL:</span>
                                                        </t>
                                                        <t t-if="col.is_numeric">
                                                            <span class="badge badge-light p-2 border font-weight-bold text-success" style="font-size: 0.9rem;">
                                                                <t t-esc="(state.columnTotals[field.id] and (state.columnTotals[field.id][col.id] || state.columnTotals[field.id][String(col.id)])) || '0.00'"/>
                                                            </span>
                                                        </t>
                                                    </td>
                                                </t>
                                                <td class="p-2 text-center align-middle bg-light"></td>
                                            </tr>
                                            <!-- Botón Agregar Fila -->
                                            <tr t-if="!state.isReadonly and (!field.single_row or !state.compositeValues[field.id] or state.compositeValues[field.id].length === 0)">
                                                <td t-att-colspan="field.columns.length + 1" class="p-2">
                                                    <button type="button" class="btn btn-sm btn-outline-primary font-weight-bold w-100 btn-add-row" t-on-click="() => this.addRow(field.id)">
                                                        <i class="fa fa-plus mr-2"></i> Agregar Nueva Fila
                                                    </button>
                                                </td>
                                            </tr>
                                        </tfoot>
                                    </table>
                                </div>
                            </t>
                        </div>
                    </t>
                    </div>
                </div>

                <div class="form-actions mt-5 pt-4 border-top d-flex align-items-center flex-wrap" t-if="state.schema.length > 0">
                    <t t-if="!state.isReadonly">
                        <button type="button" class="btn btn-primary btn-lg custom-btn-submit px-5 shadow-sm mb-2" t-on-click="submitForm" t-att-disabled="state.saving">
                            <i class="fa fa-save mr-2" t-if="!state.saving"></i>
                            <i class="fa fa-spinner fa-spin mr-2" t-if="state.saving"></i>
                            <t t-esc="state.saving ? 'Guardando...' : 'Guardar Datos'"/>
                        </button>
                        
                        <button type="button" class="btn btn-success btn-lg ml-3 px-5 shadow-sm text-white mb-2" t-on-click="submitDeliverable" t-att-disabled="state.saving" title="Enviar a evaluación del tutor">
                            <i class="fa fa-paper-plane mr-2" t-if="!state.saving"></i>
                            <t t-esc="'Enviar a Revisión'"/>
                        </button>
                    </t>
                    
                    <a t-attf-href="/project/report/pdf/{{props.projectId}}" target="_blank" class="btn btn-secondary btn-lg px-5 shadow-sm text-white mb-2" t-att-class="state.isReadonly ? '' : 'ml-3'" title="Imprimir o Descargar Proyecto Completo (PDF)">
                        <i class="fa fa-print mr-2"></i>
                        <t t-esc="'Imprimir PDF'"/>
                    </a>

                    <div t-if="state.successMessage" class="success-message-anim ml-4 text-success font-weight-bold d-flex align-items-center mb-2">
                        <div class="icon-circle-sm bg-success-light mr-2">
                            <i class="fa fa-check text-success"></i>
                        </div>
                        <t t-esc="state.successMessage"/>
                    </div>
                </div>

                <!-- Quick Create Modal -->
                <div t-if="state.quickCreateModal" class="modal-backdrop fade show" style="z-index: 1040;"></div>
                <div t-if="state.quickCreateModal" class="modal fade show d-block" tabindex="-1" role="dialog" style="z-index: 1050;">
                    <div class="modal-dialog modal-dialog-centered" role="document">
                        <div class="modal-content shadow-lg border-0 rounded-lg">
                            <div class="modal-header bg-primary text-white">
                                <h5 class="modal-title font-weight-bold"><i class="fa fa-plus-circle mr-2"></i>Crear Nuevo Material o Servicio</h5>
                                <button type="button" class="close text-white" t-on-click="closeQuickCreate">
                                    <span aria-hidden="true"><i class="fa fa-times"></i></span>
                                </button>
                            </div>
                            <div class="modal-body p-4">
                                <p class="text-muted small mb-4">El producto será guardado y sometido a evaluación. Asegúrate de escribir el nombre y seleccionar la unidad correctamente.</p>
                                <div class="form-group">
                                    <label class="font-weight-bold">Nombre del Producto / Servicio <span class="text-danger">*</span></label>
                                    <input type="text" class="form-control" placeholder="Ej: Bomba de Agua Solar" t-model="state.quickCreateData.name"/>
                                </div>
                                <div class="form-row">
                                    <div class="form-group col-md-6">
                                        <label class="font-weight-bold">Categoría de Unidad</label>
                                        <select class="form-control" t-model="state.quickCreateData.uom_category_id">
                                            <option value="">(Ninguna)</option>
                                            <t t-foreach="state.uomCategoryOptions" t-as="u" t-key="u.id">
                                                <option t-att-value="u.id"><t t-esc="u.name"/></option>
                                            </t>
                                        </select>
                                    </div>
                                    <div class="form-group col-md-6">
                                        <label class="font-weight-bold">Costo Unitario (Referencial)</label>
                                        <div class="input-group">
                                            <div class="input-group-prepend">
                                                <span class="input-group-text">$</span>
                                            </div>
                                            <input type="number" class="form-control" placeholder="0.00" t-model="state.quickCreateData.list_price"/>
                                        </div>
                                    </div>
                                </div>
                            </div>
                            <div class="modal-footer bg-light">
                                <button type="button" class="btn btn-secondary" t-on-click="closeQuickCreate" t-att-disabled="state.saving">Cancelar</button>
                                <button type="button" class="btn btn-primary px-4" t-on-click="saveQuickCreate" t-att-disabled="state.saving">
                                    <i class="fa fa-save mr-2" t-if="!state.saving"></i>
                                    <i class="fa fa-spinner fa-spin mr-2" t-if="state.saving"></i>
                                    Guardar y Seleccionar
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </form>
        </div>
    `;

    publicWidget.registry.DynamicProjectFormWidget = publicWidget.Widget.extend({
        selector: '.o_project_dynamic_form',
        
        start: function () {
            var self = this;
            return this._super.apply(this, arguments).then(function () {
                const projectId = self.$el.data('project-id');
                const phaseId = self.$el.data('phase-id');
                if (projectId) {
                    const isModal = !!phaseId;
                    self.owlComponent = new DynamicProjectForm(null, { projectId: projectId, phaseId: phaseId, isModal: isModal });
                    return self.owlComponent.mount(self.el);
                }
            });
        },
        
        destroy: function () {
            if (this.owlComponent) {
                this.owlComponent.destroy();
            }
            this._super.apply(this, arguments);
        }
    });

    publicWidget.registry.NativeProjectDataWidget = publicWidget.Widget.extend({
        selector: '.o_project_native_data',
        
        start: function () {
            var self = this;
            return this._super.apply(this, arguments).then(function () {
                const projectId = self.$el.data('project-id');
                if (projectId) {
                    self.owlComponent = new NativeProjectData(null, { projectId: projectId });
                    return self.owlComponent.mount(self.el);
                }
            });
        },
        
        destroy: function () {
            if (this.owlComponent) {
                this.owlComponent.destroy();
            }
            this._super.apply(this, arguments);
        }
    });

    return { DynamicProjectForm, NativeProjectData };
});
