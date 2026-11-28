(function () {
    function setReadonlyValue(fieldName, value) {
        const row = document.querySelector('.form-row.field-' + fieldName);
        if (!row) {
            return;
        }

        const readonly = row.querySelector('.readonly');
        if (readonly) {
            readonly.textContent = value || '-';
        }
    }

    function clearFields(fieldNames) {
        fieldNames.forEach(function (fieldName) {
            setReadonlyValue(fieldName, '');
        });
    }

    function loadRelatedInfo(selectId, pathPrefix, fieldNames) {
        const select = document.getElementById(selectId);
        if (!select) {
            return;
        }

        function getModelAdminBasePath() {
            return window.location.pathname.replace(/(?:add\/|\d+\/change\/)$/, '');
        }

        function refresh() {
            const selectedId = select.value;
            if (!selectedId) {
                clearFields(fieldNames);
                return;
            }

            fetch(getModelAdminBasePath() + pathPrefix + selectedId + '/')
                .then(function (response) {
                    if (!response.ok) {
                        throw new Error('No se pudo consultar la informacion relacionada.');
                    }
                    return response.json();
                })
                .then(function (data) {
                    fieldNames.forEach(function (fieldName) {
                        setReadonlyValue(fieldName, data[fieldName]);
                    });
                })
                .catch(function () {
                    clearFields(fieldNames);
                });
        }

        select.addEventListener('change', refresh);
        refresh();
    }

    document.addEventListener('DOMContentLoaded', function () {
        loadRelatedInfo('id_venta', 'venta-info/', [
            'venta_fecha',
            'venta_prioridad',
            'venta_destino',
            'venta_cliente',
            'venta_cajas',
            'venta_descripcion_producto',
            'venta_observaciones'
        ]);

        loadRelatedInfo('id_programacion_remolque', 'programacion-remolque-info/', [
            'venta_fecha',
            'venta_prioridad',
            'venta_destino',
            'venta_cliente',
            'venta_cajas',
            'venta_descripcion_producto',
            'venta_observaciones',
            'almacen_remolque_1',
            'almacen_remolque_2',
            'almacen_numero_remision',
            'almacen_numero_pedido',
            'almacen_numero_guia',
            'almacen_numero_vale_salida',
            'almacen_observaciones'
        ]);
    });
})();
