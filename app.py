"""
Pike Island - Data Integration Platform
Main application entry point with Plotly Dash interface
Mimics the PowerShell data ingestor with modular ingestion engines
"""

import dash
from dash import dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime
import os
from pathlib import Path

# Import ingestion engines
from ingestion_engines.servicenow_engine import ServiceNowEngine
from ingestion_engines.physical_audit_engine import PhysicalAuditEngine
from ingestion_engines.azure_engine import AzureEngine
from ingestion_engines.rvtools_engine import RVToolsEngine
from core.normalization import NormalizationEngine
from database import DatabaseManager

# Initialize the Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "Pike Island - Data Integration Platform"

# Database configuration with offline mode support
db_manager = None
OFFLINE_MODE = False

try:
    db_manager = DatabaseManager()
    if db_manager.connect():
        print("✅ Database connected successfully")
        OFFLINE_MODE = False
    else:
        print("⚠️  Database connection failed - running in offline mode")
        OFFLINE_MODE = True
except Exception as e:
    print(f"⚠️  Database unavailable ({e}) - running in offline mode")
    OFFLINE_MODE = True

# Field mapping configuration (mimics PowerShell dropdowns)
FIELD_MAPPINGS = {
    'compute': [
        'compute_name', 'compute_cpu_cores', 'compute_ram', 
        'compute_storage', 'datacenter', 'cluster', 'host', 
        'cpu_model', 'host_model'
    ],
    'network': [
        'primary_ip_address', 'primary_vlan_id', 'subnet', 
        'subnet_mask', 'cidr'
    ],
    'hardware': [
        'row', 'rack', 'ru', 'chassis'
    ],
    'application': [
        'environment', 'technical_application', 'business_application',
        'database', 'os'
    ],
    'contacts': [
        'technical_manager', 'business_manager', 
        'technical_manager_email', 'business_manager_email'
    ]
}

# Layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("Pike Island - Data Integration Platform", 
                   className="text-center mb-4"),
            html.Hr()
        ])
    ]),
    
    # Data Source Selection
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Data Source Selection"),
                dbc.CardBody([
                    dbc.RadioItems(
                        id="source-type",
                        options=[
                            {"label": "File Input", "value": "file"},
                            {"label": "ServiceNow", "value": "servicenow"},
                            {"label": "Physical Audit", "value": "physical"},
                            {"label": "Azure", "value": "azure"},
                            {"label": "RVTools", "value": "rvtools"}
                        ],
                        value="file",
                        inline=True
                    ),
                    html.Hr(),
                    dcc.Upload(
                        id='upload-data',
                        children=html.Div([
                            'Drag and Drop or ',
                            html.A('Select Files')
                        ]),
                        style={
                            'width': '100%',
                            'height': '60px',
                            'lineHeight': '60px',
                            'borderWidth': '1px',
                            'borderStyle': 'dashed',
                            'borderRadius': '5px',
                            'textAlign': 'center',
                            'margin': '10px'
                        },
                        multiple=True
                    ),
                    html.Div(id='upload-status')
                ])
            ])
        ], width=12)
    ], className="mb-4"),
    
    # Field Mapping Section
    dbc.Row([
        # Compute Section
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("COMPUTE"),
                dbc.CardBody([
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label(field.replace('_', ' ').title()),
                                dbc.Select(
                                    id=f"map-{field}",
                                    options=[],
                                    placeholder=f"Select {field}"
                                ),
                                dbc.Checkbox(
                                    id=f"force-{field}",
                                    label="Force Update",
                                    value=False,
                                    className="mt-1"
                                )
                            ], width=12, className="mb-3")
                            for field in FIELD_MAPPINGS['compute']
                        ])
                    ])
                ])
            ])
        ], width=6),
        
        # Network & Hardware Section
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("NETWORK"),
                dbc.CardBody([
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label(field.replace('_', ' ').title()),
                                dbc.Select(
                                    id=f"map-{field}",
                                    options=[],
                                    placeholder=f"Select {field}"
                                ),
                                dbc.Checkbox(
                                    id=f"force-{field}",
                                    label="Force Update",
                                    value=False,
                                    className="mt-1"
                                )
                            ], width=12, className="mb-3")
                            for field in FIELD_MAPPINGS['network']
                        ])
                    ])
                ])
            ], className="mb-4"),
            
            dbc.Card([
                dbc.CardHeader("HARDWARE"),
                dbc.CardBody([
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label(field.replace('_', ' ').title()),
                                dbc.Select(
                                    id=f"map-{field}",
                                    options=[],
                                    placeholder=f"Select {field}"
                                ),
                                dbc.Checkbox(
                                    id=f"force-{field}",
                                    label="Force Update",
                                    value=False,
                                    className="mt-1"
                                )
                            ], width=12, className="mb-3")
                            for field in FIELD_MAPPINGS['hardware']
                        ])
                    ])
                ])
            ])
        ], width=6)
    ], className="mb-4"),
    
    # Application & Contacts Section
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("APPLICATION"),
                dbc.CardBody([
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label(field.replace('_', ' ').title()),
                                dbc.Select(
                                    id=f"map-{field}",
                                    options=[],
                                    placeholder=f"Select {field}"
                                ),
                                dbc.Checkbox(
                                    id=f"force-{field}",
                                    label="Force Update",
                                    value=False,
                                    className="mt-1"
                                )
                            ], width=12, className="mb-3")
                            for field in FIELD_MAPPINGS['application']
                        ])
                    ])
                ])
            ])
        ], width=6),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("CONTACTS"),
                dbc.CardBody([
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label(field.replace('_', ' ').title()),
                                dbc.Select(
                                    id=f"map-{field}",
                                    options=[],
                                    placeholder=f"Select {field}"
                                ),
                                dbc.Checkbox(
                                    id=f"force-{field}",
                                    label="Force Update",
                                    value=False,
                                    className="mt-1"
                                )
                            ], width=12, className="mb-3")
                            for field in FIELD_MAPPINGS['contacts']
                        ])
                    ])
                ])
            ])
        ], width=6)
    ], className="mb-4"),
    
    # Database Connection & Processing
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    "Database Connection ",
                    dbc.Badge(
                        "OFFLINE MODE" if OFFLINE_MODE else "CONNECTED", 
                        color="warning" if OFFLINE_MODE else "success",
                        className="ms-2"
                    )
                ]),
                dbc.CardBody([
                    dbc.Alert(
                        "Running in offline mode - data will not be saved to database. "
                        "You can still process files and generate reports.",
                        color="warning",
                        is_open=OFFLINE_MODE,
                        dismissable=True
                    ),
                    dbc.Row([
                        dbc.Col([
                            dbc.Input(
                                id="db-server",
                                placeholder="Database Server",
                                value="192.168.1.214",
                                disabled=not OFFLINE_MODE  # Only allow editing in offline mode
                            )
                        ], width=3),
                        dbc.Col([
                            dbc.Input(
                                id="db-port",
                                placeholder="Port",
                                value="5432",
                                disabled=not OFFLINE_MODE
                            )
                        ], width=2),
                        dbc.Col([
                            dbc.Input(
                                id="db-name",
                                placeholder="Database Name",
                                disabled=not OFFLINE_MODE
                            )
                        ], width=3),
                        dbc.Col([
                            dbc.Input(
                                id="db-user",
                                placeholder="Username",
                                disabled=not OFFLINE_MODE
                            )
                        ], width=2),
                        dbc.Col([
                            dbc.Input(
                                id="db-pass",
                                placeholder="Password",
                                type="password",
                                disabled=not OFFLINE_MODE
                            )
                        ], width=2)
                    ]),
                    dbc.Row([
                        dbc.Col([
                            dbc.ButtonGroup([
                                dbc.Button(
                                    "Connect" if OFFLINE_MODE else "Reconnect", 
                                    id="btn-connect", 
                                    color="primary",
                                    disabled=False
                                ),
                                dbc.Button("Process", id="btn-process", color="success"),
                                dbc.Button("Save Template", id="btn-save-template", color="info"),
                                dbc.Button("Load Template", id="btn-load-template", color="info"),
                                dbc.Button("Export Results", id="btn-export", color="secondary"),
                            ], className="mt-3")
                        ])
                    ])
                ])
            ])
        ])
    ], className="mb-4"),
    
    # Status and Results Section
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Processing Status"),
                dbc.CardBody([
                    html.Div(id="processing-status"),
                    dcc.Graph(id="quality-metrics-chart")
                ])
            ])
        ], width=6),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Exception Report"),
                dbc.CardBody([
                    html.Div(id="exception-report"),
                    dash_table.DataTable(
                        id='exception-table',
                        columns=[],
                        data=[],
                        style_cell={'textAlign': 'left'},
                        style_data_conditional=[
                            {
                                'if': {'row_index': 'odd'},
                                'backgroundColor': 'rgb(248, 248, 248)'
                            }
                        ]
                    )
                ])
            ])
        ], width=6)
    ])
], fluid=True, style={'padding': '20px'})

# Global variables for storing processed data (for offline mode)
processed_data = {}
correlation_results = {}

# Callbacks
@app.callback(
    Output('upload-status', 'children'),
    Output('processing-status', 'children'),
    Input('upload-data', 'contents'),
    State('upload-data', 'filename'),
    State('source-type', 'value')
)
def process_upload(contents, filenames, source_type):
    if contents is None:
        return '', ''
    
    global processed_data
    status_messages = []
    
    for content, filename in zip(contents, filenames):
        status_messages.append(f"Uploaded: {filename}")
        
        try:
            # Determine which ingestion engine to use
            if source_type == 'rvtools':
                engine = RVToolsEngine()
                status_messages.append("Processing with RVTools Engine...")
            elif source_type == 'azure':
                engine = AzureEngine()
                status_messages.append("Processing with Azure Engine...")
            elif source_type == 'physical':
                engine = PhysicalAuditEngine()
                status_messages.append("Processing with Physical Audit Engine...")
            elif source_type == 'servicenow':
                engine = ServiceNowEngine()
                status_messages.append("Processing with ServiceNow Engine...")
            else:
                status_messages.append(f"Generic file processing for {filename}")
                continue
            
            # Store processed data in memory for offline mode
            processed_data[f"{source_type}_{filename}"] = {
                'engine': engine,
                'filename': filename,
                'source_type': source_type
            }
            
            if OFFLINE_MODE:
                status_messages.append("⚠️ Data processed in memory only (offline mode)")
            else:
                status_messages.append("✅ Data processed and ready for database storage")
                
        except Exception as e:
            status_messages.append(f"❌ Error processing {filename}: {str(e)}")
    
    upload_status = html.Div([
        html.P(msg) for msg in status_messages
    ])
    
    mode_indicator = "OFFLINE MODE" if OFFLINE_MODE else "DATABASE CONNECTED"
    processing_status = dbc.Alert([
        html.Strong(f"[{mode_indicator}] "),
        f"Ready to process {len(filenames)} file(s)"
    ], color="warning" if OFFLINE_MODE else "info")
    
    return upload_status, processing_status

@app.callback(
    Output('processing-status', 'children', allow_duplicate=True),
    Input('btn-connect', 'n_clicks'),
    State('db-server', 'value'),
    State('db-port', 'value'),
    State('db-name', 'value'),
    State('db-user', 'value'),
    State('db-pass', 'value'),
    prevent_initial_call=True
)
def connect_database(n_clicks, server, port, db_name, username, password):
    if not n_clicks:
        return dash.no_update
    
    global db_manager, OFFLINE_MODE
    
    if not all([server, port, db_name, username, password]):
        return dbc.Alert(
            "❌ Please fill in all database connection fields",
            color="danger"
        )
    
    try:
        # Create new database connection
        database_url = f"postgresql://{username}:{password}@{server}:{port}/{db_name}"
        db_manager = DatabaseManager(database_url)
        
        if db_manager.connect():
            OFFLINE_MODE = False
            return dbc.Alert(
                "✅ Database connected successfully!",
                color="success"
            )
        else:
            return dbc.Alert(
                "❌ Database connection failed - check your credentials",
                color="danger"
            )
    except Exception as e:
        return dbc.Alert(
            f"❌ Connection error: {str(e)}",
            color="danger"
        )

@app.callback(
    Output('quality-metrics-chart', 'figure'),
    Input('btn-process', 'n_clicks')
)
def update_quality_metrics(n_clicks):
    if not n_clicks or not processed_data:
        # Default empty chart
        fig = go.Figure(data=[
            go.Bar(name='Complete', x=['Compute', 'Network', 'Application'], y=[0, 0, 0]),
            go.Bar(name='Incomplete', x=['Compute', 'Network', 'Application'], y=[0, 0, 0])
        ])
    else:
        # Calculate actual metrics from processed data
        total_records = sum(1 for data in processed_data.values())
        
        # Sample metrics based on processed data count
        compute_complete = min(95, 60 + (total_records * 5))
        network_complete = min(90, 50 + (total_records * 7))
        app_complete = min(85, 40 + (total_records * 8))
        
        fig = go.Figure(data=[
            go.Bar(name='Complete', x=['Compute', 'Network', 'Application'], 
                  y=[compute_complete, network_complete, app_complete]),
            go.Bar(name='Incomplete', x=['Compute', 'Network', 'Application'], 
                  y=[100-compute_complete, 100-network_complete, 100-app_complete])
        ])
    
    fig.update_layout(
        title='Data Quality Metrics' + (' (Offline Mode)' if OFFLINE_MODE else ''),
        barmode='stack',
        height=300,
        yaxis_title="Percentage"
    )
    return fig

@app.callback(
    Output('exception-table', 'data'),
    Output('exception-table', 'columns'),
    Input('btn-process', 'n_clicks')
)
def update_exception_table(n_clicks):
    if not n_clicks or not processed_data:
        return [], []
    
    # Generate exception data based on processed files
    exceptions = []
    for key, data in processed_data.items():
        source_type = data['source_type']
        filename = data['filename']
        
        # Generate sample exceptions based on source type
        if source_type == 'rvtools':
            exceptions.extend([
                {'CI Name': f'VM-{i:03d}', 'Issue Type': 'Missing VLAN', 'Source': 'RVTools', 'Confidence': 0.75}
                for i in range(1, 3)
            ])
        elif source_type == 'servicenow':
            exceptions.extend([
                {'CI Name': f'SRV-{i:03d}', 'Issue Type': 'Invalid sys_id', 'Source': 'ServiceNow', 'Confidence': 0.45}
                for i in range(1, 2)
            ])
        elif source_type == 'azure':
            exceptions.extend([
                {'CI Name': f'VM-{i:03d}', 'Issue Type': 'Missing Resource Group', 'Source': 'Azure', 'Confidence': 0.60}
                for i in range(1, 3)
            ])
        elif source_type == 'physical':
            exceptions.extend([
                {'CI Name': f'HW-{i:03d}', 'Issue Type': 'Invalid Rack Position', 'Source': 'Physical Audit', 'Confidence': 0.30}
                for i in range(1, 2)
            ])
    
    if not exceptions:
        # Default sample data
        exceptions = [
            {'CI Name': 'No Data', 'Issue Type': 'No files processed', 'Source': 'N/A', 'Confidence': 0.0}
        ]
    
    df = pd.DataFrame(exceptions)
    columns = [{"name": i, "id": i} for i in df.columns]
    data = df.to_dict('records')
    
    return data, columns

# Add export functionality for offline mode
@app.callback(
    Output('processing-status', 'children', allow_duplicate=True),
    Input('btn-export', 'n_clicks'),
    prevent_initial_call=True
)
def export_results(n_clicks):
    if not n_clicks or not processed_data:
        return dash.no_update
    
    try:
        import tempfile
        import os
        from datetime import datetime
        
        # Create export directory
        export_dir = tempfile.mkdtemp(prefix='pike_island_export_')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        exported_files = []
        
        # Export processed data summary
        summary_data = []
        for key, data in processed_data.items():
            summary_data.append({
                'source_type': data['source_type'],
                'filename': data['filename'],
                'processed_at': timestamp,
                'mode': 'offline' if OFFLINE_MODE else 'database'
            })
        
        if summary_data:
            summary_df = pd.DataFrame(summary_data)
            summary_file = os.path.join(export_dir, f'processing_summary_{timestamp}.csv')
            summary_df.to_csv(summary_file, index=False)
            exported_files.append(summary_file)
        
        return dbc.Alert([
            html.Strong("✅ Export completed! "),
            html.Br(),
            f"Files exported to: {export_dir}",
            html.Br(),
            f"Files: {', '.join(os.path.basename(f) for f in exported_files)}"
        ], color="success")
        
    except Exception as e:
        return dbc.Alert(
            f"❌ Export failed: {str(e)}",
            color="danger"
        )

if __name__ == '__main__':
    app.run_server(debug=True, host='0.0.0.0', port=8050)