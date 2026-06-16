from flask import Flask, render_template_string, jsonify
import paho.mqtt.client as mqtt

app = Flask(__name__)

# Memoria temporal para los últimos 50 datos
datos_y = []
datos_x = []

# Función que procesa los datos entrantes de la ESP32
def on_message(client, userdata, msg):
    try:
        temp = float(msg.payload.decode('utf-8'))
        datos_y.append(temp)
        datos_x.append(len(datos_y))
        
        # Mantener el arreglo limpio para no saturar la RAM
        if len(datos_y) > 50:
            datos_y.pop(0)
            datos_x.pop(0)
    except:
        pass

# Cliente MQTT versión 2
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_message = on_message
client.connect("IP_DE_TU_WINDOWS", 1883, 60) # ¡Recuerda poner tu IP real aquí!
client.subscribe("estacion/temperatura")
client.loop_start()

# Plantilla HTML con diseño moderno
PAGINA_HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard Termopar</title>
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style> 
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body { 
            font-family: 'Poppins', sans-serif; 
            background: linear-gradient(135deg, #1e1e2f, #2a2a40); 
            color: #ffffff;
            min-height: 100vh;
            padding: 40px 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
        } 
        .header {
            text-align: center;
            margin-bottom: 30px;
        }
        .header h1 {
            font-size: 2.2rem;
            color: #ff6b6b;
            text-shadow: 0 0 10px rgba(255, 107, 107, 0.3);
        }
        .header p {
            color: #a0a0b5;
            font-size: 1rem;
        }
        .dashboard-container {
            width: 100%;
            max-width: 900px;
            display: grid;
            grid-template-columns: 1fr;
            gap: 20px;
        }
        .card {
            background: #27293d;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0px 10px 30px rgba(0,0,0,0.3);
            border-top: 3px solid #ff4b2b;
        }
        .current-temp-card {
            text-align: center;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
        }
        .current-temp-title {
            font-size: 1.2rem;
            color: #a0a0b5;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        .current-temp-value {
            font-size: 4rem;
            font-weight: 600;
            color: #ff4b2b;
            text-shadow: 0 0 20px rgba(255, 75, 43, 0.4);
            display: flex;
            align-items: center;
            gap: 15px;
        }
        .chart-container {
            position: relative;
            height: 400px;
            width: 100%;
        }
        
        @media (min-width: 768px) {
            .dashboard-container {
                grid-template-columns: 1fr 2.5fr;
            }
            .current-temp-card {
                justify-content: center;
            }
            .chart-container {
                height: 400px;
            }
        }
    </style>
</head>
<body>

    <div class="header">
        <h1><i class="fa-solid fa-fire-flame-curved"></i> Monitoreo Térmico</h1>
        <p>Lectura del Termopar en Tiempo Real</p>
    </div>

    <div class="dashboard-container">
        <div class="card current-temp-card">
            <div class="current-temp-title">Temp. Actual</div>
            <div class="current-temp-value">
                <i class="fa-solid fa-temperature-half"></i>
                <span id="valor-actual">--</span>°
            </div>
        </div>

        <div class="card">
            <div class="chart-container">
                <canvas id="grafica"></canvas>
            </div>
        </div>
    </div>

    <script>
        const ctx = document.getElementById('grafica').getContext('2d');
        
        // Crear un degradado de color para la gráfica
        let gradient = ctx.createLinearGradient(0, 0, 0, 400);
        gradient.addColorStop(0, 'rgba(255, 75, 43, 0.5)'); // Naranja rojizo arriba
        gradient.addColorStop(1, 'rgba(255, 75, 43, 0.0)'); // Transparente abajo

        const chart = new Chart(ctx, {
            type: 'line',
            data: { 
                labels: [], 
                datasets: [{ 
                    label: 'Temperatura °C', 
                    borderColor: '#ff4b2b', 
                    backgroundColor: gradient,
                    borderWidth: 3,
                    pointBackgroundColor: '#fff',
                    pointBorderColor: '#ff4b2b',
                    pointBorderWidth: 2,
                    pointRadius: 3,
                    pointHoverRadius: 6,
                    data: [], 
                    fill: true, // Habilita el degradado abajo de la línea
                    tension: 0.4 // Hace las curvas más suaves
                }] 
            },
            options: { 
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                plugins: {
                    legend: {
                        labels: { color: '#ffffff' }
                    }
                },
                scales: {
                    x: {
                        grid: { color: 'rgba(255, 255, 255, 0.1)' },
                        ticks: { color: '#a0a0b5' }
                    },
                    y: {
                        grid: { color: 'rgba(255, 255, 255, 0.1)' },
                        ticks: { color: '#a0a0b5' },
                        suggestedMin: 15,
                        suggestedMax: 50
                    }
                }
            }
        });

        // Pide los datos nuevos al servidor Flask cada 1 segundo (1000 ms)
        setInterval(() => {
            fetch('/datos')
                .then(res => res.json())
                .then(data => {
                    chart.data.labels = data.x;
                    chart.data.datasets[0].data = data.y;
                    chart.update();

                    // Actualizar el número gigante de la temperatura actual
                    if (data.y.length > 0) {
                        let ultimaTemp = data.y[data.y.length - 1];
                        document.getElementById('valor-actual').innerText = ultimaTemp.toFixed(1);
                    }
                });
        }, 1000);
    </script>
</body>
</html>
"""

# Rutas del servidor Flask
@app.route('/')
def index():
    return render_template_string(PAGINA_HTML)

@app.route('/datos')
def datos():
    return jsonify({"x": datos_x, "y": datos_y})

if __name__ == '__main__':
    # El puerto 5000 se expone a toda tu red local (0.0.0.0)
    app.run(host='0.0.0.0', port=5000)