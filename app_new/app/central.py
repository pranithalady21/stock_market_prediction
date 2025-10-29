import sqlalchemy as sa
import plotly.graph_objects as go
from sqlalchemy import insert
from .server import db
from .models import gapminder, user
import flask
from flask import session

from dash import Dash, html, dcc, Input, Output, page_container, State, dash_table
from dash.exceptions import PreventUpdate
import dash._pages
import dash_bootstrap_components as dbc
#model imports
import yfinance as yf
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, LSTM
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from sklearn.metrics import mean_absolute_percentage_error, r2_score
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

from sklearn.tree import DecisionTreeRegressor

from sklearn.ensemble import RandomForestRegressor

from sklearn.svm import SVR




def create_dashapp(server):
    # Initialize the app
    # global app
    app = Dash(__name__, server=server, use_pages=True, external_stylesheets=[dbc.themes.BOOTSTRAP]) 
    
    app.server.config['SECRET_KEY'] = 'my_key'
     
    class CurrentUser():
        curr_user = None
        





    navbar = dbc.NavbarSimple(
    children=[
        dbc.NavItem(dbc.NavLink("SignUp", href="/signup")),
        dbc.NavItem(dbc.NavLink("SignIn", href="/")),
    ],
    brand="",
    brand_href="#",
    color="#004A77",
    # dark=True,
    className='navbar',
    dark=True
    )
    # App layout
    app.layout = html.Div([
        dcc.Location(id='url', refresh=False),
        page_container

        
    ])

    @app.server.route('/on_post', methods=['POST'])
    def on_post():
        data = flask.request.form
        username = data['username']
        email = data['email']
        password = data['password']
        user_exists = bool(db.session.query(user).filter_by(username=username).scalar()) and bool(db.session.query(user).filter_by(password=password).first() ) # Replace with actual method to check credentials
        if user_exists:
            return '{} user already exists. Try a different username or password'.format(username)
        else:
            db.session.add(user(index=db.session.query(user).count()+1, username=username, email=email, password=password))
            db.session.commit()
            return '{} user has signed up successfully'.format(username)
        
        
    @app.server.route('/signin', methods=['POST'])
    def signin():
        data = flask.request.form
        username = data['username']
        
        password = data['password']
        user_exists = bool(db.session.query(user).filter_by(username=username).scalar()) and bool(db.session.query(user).filter_by(password=password).first() ) # Replace with actual method to check credentials
        if user_exists:
            session['username'] = username
            email = db.session.query(user.email).filter(user.username == username).first()
            session['email'] = email[0]
            return flask.redirect('/graphs')
        else:
            return 'Invalid username or password, or {} user does not exist. Try again'.format(username)
        
    
    @app.server.route('/clear_session')
    def clear_session():
        session.clear()
        return flask.redirect('/')   
    
    
    @app.callback(
        Output(component_id='first-graph', component_property='figure'),
        Output(component_id='second-graph', component_property='figure'),
        Output(component_id='mape-markdown', component_property='children'),
        Output(component_id='table-container', component_property='children'),
        Output(component_id='metric-div', component_property='children'),
        Output(component_id='metric-graph', component_property='figure'),
        


        
        Input(component_id='controls', component_property='value'),
        Input(component_id='controls1',component_property='value'),
        Input(component_id='metric-dropdown', component_property='value')

        

    )
    def update_graph(company, select_model, period):     
        # CurrentUser.curr_user = data



        def model_selection(select_model, data, future_date):
            if select_model == 'LR':
                data = data[['Close']]
                dataset = data.values
                training_data_len = int(np.ceil(len(dataset) * 0.8))
                scaler = MinMaxScaler(feature_range=(0, 1))
                scaled_data = scaler.fit_transform(dataset)

                # Prepare training data
                train_data = scaled_data[:training_data_len, :]
                x_train, y_train = [], []
                for i in range(60, len(train_data)):
                    x_train.append(train_data[i-60:i, 0])
                    y_train.append(train_data[i, 0])
                x_train, y_train = np.array(x_train), np.array(y_train)

                # Train linear regression model
                model = LinearRegression()
                model.fit(x_train, y_train)

                # Prepare test data
                test_data = scaled_data[training_data_len - 60:, :]
                x_test = []
                y_test = dataset[training_data_len:, :]
                for i in range(60, len(test_data)):
                    x_test.append(test_data[i-60:i, 0])
                x_test = np.array(x_test)

                # Make predictions
                predictions = model.predict(x_test)
                predictions = predictions.reshape(-1, 1)
                predictions = scaler.inverse_transform(predictions)
                predictions = predictions.flatten()  # Convert to 1D array for DataFrame assignment
                predictions = predictions.flatten()  # Convert to 1D array for DataFrame assignment

                mape = mean_absolute_percentage_error(y_test.flatten(), predictions)
                r2 = r2_score(y_test.flatten(), predictions)


                # Predict future date
                last_sequence = dataset[-60:]
                last_sequence_scaled = scaler.transform(last_sequence)
                x_input = np.reshape(last_sequence_scaled, (1, 60))
                future_prediction_scaled = model.predict(x_input)
                future_prediction = scaler.inverse_transform(future_prediction_scaled.reshape(-1, 1))

                # Plot results
                train = data.iloc[:training_data_len]
                valid = data.iloc[training_data_len:]
                valid = valid.copy()  # Create a copy to avoid SettingWithCopyWarning
                valid['Predictions'] = predictions

                fig = go.Figure()
                fig.add_trace(go.Scatter(x=train.index, y=train['Close'], mode='lines', name='Train', line=dict(color='blue')))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Close'], mode='lines', name='Val', line=dict(color='red')))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Predictions'], mode='lines', name='Predictions', line=dict(color='green')))
                fig.add_trace(go.Scatter(x=[future_date], y=[future_prediction[0, 0]], mode='markers', name='Future Prediction', marker=dict(color='LightSkyBlue', size=10)))
                
                r2 = r2_score(y_test, predictions)
                final_pred_price = f"Predicted closing price for {company} with {select_model} on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0, 0]:.2f} with {r2*100:.2f}% accuracy"
                fig.update_layout(
                title=final_pred_price,
                xaxis_title='Date',
                yaxis_title='Close Price (INR)',
                legend=dict(x=0, y=1, traceorder='normal'),
                template='plotly_dark'
                )
                # final_pred_price = f"Predicted closing price for {company} on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0, 0]:.2f}"
                return fig, mape, r2, final_pred_price
            

            elif select_model == 'LSTM':
                data = data[['Close']]
                dataset = data.values
                training_data_len = int(np.ceil(len(dataset) * 0.8))
                scaler = MinMaxScaler(feature_range=(0, 1))
                scaled_data = scaler.fit_transform(dataset)
                train_data = scaled_data[0:int(training_data_len), :]
                x_train = []
                y_train = []
                for i in range(60, len(train_data)):
                    x_train.append(train_data[i-60:i, 0])
                    y_train.append(train_data[i, 0])
                x_train, y_train = np.array(x_train), np.array(y_train)
                x_train = np.reshape(x_train, (x_train.shape[0], x_train.shape[1], 1))


                model = Sequential()
                model.add(LSTM(units=50, return_sequences=True, input_shape=(60, 1)))
                model.add(LSTM(units=50, return_sequences=False))
                model.add(Dense(units=25))
                model.add(Dense(units=1))
                model.compile(optimizer='adam', loss='mean_squared_error')
                    


                model.fit(x_train, y_train, batch_size=1, epochs=2)


                test_data = scaled_data[training_data_len - 60:, :]
                x_test = []
                y_test = dataset[training_data_len:, :]
                for i in range(60, len(test_data)):
                    x_test.append(test_data[i-60:i, 0])
                x_test = np.array(x_test)
                x_test = np.reshape(x_test, (x_test.shape[0], x_test.shape[1], 1))
                predictions = model.predict(x_test)
                predictions = scaler.inverse_transform(predictions)
                predictions = predictions.flatten()  # Convert to 1D array for DataFrame assignment

                data = data[['Close']]
                dataset = data.values
                
                last_sequence = dataset[-60:]
                last_sequence_scaled = scaler.transform(last_sequence)
                x_input = np.reshape(last_sequence_scaled, (1, last_sequence_scaled.shape[0], 1))
                future_prediction_scaled = model.predict(x_input)
                future_prediction = scaler.inverse_transform(future_prediction_scaled)

                train = data.iloc[:training_data_len]
                valid = data.iloc[training_data_len:]
                valid = valid.copy()  # Create a copy to avoid SettingWithCopyWarning
                valid['Predictions'] = predictions
                fig = go.Figure()
                future_price = future_prediction[0, 0]
                fig.add_trace(go.Scatter(x=train.index, y=train['Close'], mode='lines', name='Train'))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Close'], mode='lines', name='Val'))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Predictions'], mode='lines', name='Predictions'))
                fig.add_trace(go.Scatter(x=[future_date], y=[future_prediction[0, 0]], mode='markers', name='Future Prediction',marker=dict(color='LightSkyBlue', size=10)))
                r2 = r2_score(y_test, predictions)
                final_pred_price = f"Predicted closing price for {company} with {select_model} on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0, 0]:.2f} with {r2*100:.2f}% accuracy"
                
                fig.update_layout(
                    title=final_pred_price,
                    xaxis_title='Date',
                    yaxis_title='Close Price (INR)',
                    legend=dict(x=0, y=1, traceorder='normal'),
                    template='plotly_dark'
                )
                # final_pred_price = f"Predicted closing price for {company} on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0, 0]:.2f}"
                    
                mape = mean_absolute_percentage_error(y_test, predictions)
                
                return fig, mape, r2, final_pred_price
            

            
            elif select_model == 'DT':
                data = data[['Close']]
                dataset = data.values
                training_data_len = int(np.ceil(len(dataset) * 0.8))
                scaler = MinMaxScaler(feature_range=(0, 1))
                scaled_data = scaler.fit_transform(dataset)
                train_data = scaled_data[:training_data_len, :]
                x_train, y_train = [], []
                for i in range(60, len(train_data)):
                    x_train.append(train_data[i-60:i, 0])
                    y_train.append(train_data[i, 0])
                x_train, y_train = np.array(x_train), np.array(y_train)
                


                model = DecisionTreeRegressor()
                model.fit(x_train, y_train)
                


                test_data = scaled_data[training_data_len - 60:, :]
                x_test = []
                y_test = dataset[training_data_len:, :]
                for i in range(60, len(test_data)):
                    x_test.append(test_data[i-60:i, 0])
                x_test = np.array(x_test)
                predictions = model.predict(x_test)
                predictions = predictions.reshape(-1, 1)
                predictions = scaler.inverse_transform(predictions)
                predictions = predictions.flatten()  # Convert to 1D array for DataFrame assignment
                data = data[['Close']]
                dataset = data.values
                last_sequence = dataset[-60:]
                last_sequence_scaled = scaler.transform(last_sequence)
                x_input = np.reshape(last_sequence_scaled, (1, 60))
                future_prediction_scaled = model.predict(x_input)
                future_prediction = scaler.inverse_transform(future_prediction_scaled.reshape(-1,1))
                future_price=future_prediction[0,0]

                mape = mean_absolute_percentage_error(y_test.flatten(), predictions)
                r2 = r2_score(y_test.flatten(), predictions)
                

                train = data.iloc[:training_data_len]
                valid = data.iloc[training_data_len:]
                valid = valid.copy()  # Create a copy to avoid SettingWithCopyWarning
                valid['Predictions'] = predictions
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=train.index, y=train['Close'], mode='lines', name='Train'))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Close'], mode='lines', name='Val'))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Predictions'], mode='lines', name='Predictions'))
                fig.add_trace(go.Scatter(x=[future_date], y=[future_prediction[0,0]], mode='markers', name='Future Prediction', marker=dict(color='LightSkyBlue', size=10)))
                final_pred_price = f"Predicted closing price for {company} with {select_model} on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0, 0]:.2f} with {r2*100:.2f}% accuracy"

                fig.update_layout(
                    title=final_pred_price,
                    xaxis_title='Date',
                    yaxis_title='Close Price INR (₹)',
                    legend=dict(x=0, y=1, traceorder='normal'),
                    template='plotly_dark'
                )
                print(f"Predicted closing price for on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0,0]:.2f}")
                
                return fig, mape, r2, final_pred_price
            

            elif select_model == 'RF':
                data = data[['Close']]
                dataset = data.values
                training_data_len = int(np.ceil(len(dataset) * 0.8))
                scaler = MinMaxScaler(feature_range=(0, 1))
                scaled_data = scaler.fit_transform(dataset)
                train_data = scaled_data[:training_data_len, :]
                x_train, y_train = [], []
                for i in range(60, len(train_data)):
                    x_train.append(train_data[i-60:i, 0])
                    y_train.append(train_data[i, 0])
                x_train, y_train = np.array(x_train), np.array(y_train)


                model = RandomForestRegressor()
                model.fit(x_train, y_train)
                

                test_data = scaled_data[training_data_len - 60:, :]
                x_test = []
                y_test = dataset[training_data_len:, :]
                for i in range(60, len(test_data)):
                    x_test.append(test_data[i-60:i, 0])
                x_test = np.array(x_test)
                predictions = model.predict(x_test)
                predictions = predictions.reshape(-1, 1)
                predictions = scaler.inverse_transform(predictions)
                predictions = predictions.flatten()  # Convert to 1D array for DataFrame assignment

                mape = mean_absolute_percentage_error(y_test.flatten(), predictions)
                r2 = r2_score(y_test.flatten(), predictions)
                data = data[['Close']]
                dataset = data.values
                last_sequence = dataset[-60:]
                last_sequence_scaled = scaler.transform(last_sequence)
                x_input = np.reshape(last_sequence_scaled, (1, 60))
                future_prediction_scaled = model.predict(x_input)
                future_prediction= scaler.inverse_transform(future_prediction_scaled.reshape(-1, 1))

                train = data.iloc[:training_data_len]
                valid = data.iloc[training_data_len:]
                valid = valid.copy()  # Create a copy to avoid SettingWithCopyWarning
                valid['Predictions'] = predictions
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=train.index, y=train['Close'], mode='lines', name='Train'))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Close'], mode='lines', name='Val'))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Predictions'], mode='lines', name='Predictions'))
                fig.add_trace(go.Scatter(x=[future_date], y=[future_prediction[0,0]], mode='markers', name='Future Prediction', marker=dict(color='LightSkyBlue', size=10)))
                final_pred_price = f"Predicted closing price for {company} with {select_model} on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0, 0]:.2f} with {r2*100:.2f}% accuracy"

                fig.update_layout(
                    title=final_pred_price,
                    xaxis_title='Date',
                    yaxis_title='Close Price INR (₹)',
                    legend=dict(x=0, y=1, traceorder='normal'),
                    template='plotly_dark'
                )
                # print(f"Predicted closing price for  on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0,0]:.2f}")
                
                return fig, mape, r2, final_pred_price
            
            
            elif select_model == 'SVM':
                data = data[['Close']]
                dataset = data.values
                training_data_len = int(np.ceil(len(dataset) * 0.8))
                scaler = MinMaxScaler(feature_range=(0, 1))
                scaled_data = scaler.fit_transform(dataset)
                train_data = scaled_data[:training_data_len, :]
                x_train, y_train = [], []
                for i in range(60, len(train_data)):
                    x_train.append(train_data[i-60:i, 0])
                    y_train.append(train_data[i, 0])
                x_train, y_train = np.array(x_train), np.array(y_train)
            


                model = SVR(kernel='rbf', C=1e3, gamma=0.1)
                model.fit(x_train, y_train)
                


                test_data = scaled_data[training_data_len - 60:, :]
                x_test = []
                y_test = dataset[training_data_len:, :]
                for i in range(60, len(test_data)):
                    x_test.append(test_data[i-60:i, 0])
                x_test = np.array(x_test)
                predictions = model.predict(x_test)
                predictions = predictions.reshape(-1, 1)
                predictions = scaler.inverse_transform(predictions)
                predictions = predictions.flatten()  # Convert to 1D array for DataFrame assignment
                data = data[['Close']]
                dataset = data.values
                last_sequence = dataset[-60:]
                last_sequence_scaled = scaler.transform(last_sequence)
                x_input = np.reshape(last_sequence_scaled, (1, 60))
                future_prediction_scaled = model.predict(x_input)
                future_prediction = scaler.inverse_transform(future_prediction_scaled.reshape(-1, 1))
                mape = mean_absolute_percentage_error(y_test, predictions)
                r2 = r2_score(y_test, predictions)
                train = data.iloc[:training_data_len]
                valid = data.iloc[training_data_len:]
                valid = valid.copy()  # Create a copy to avoid SettingWithCopyWarning
                valid['Predictions'] = predictions
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=train.index, y=train['Close'], mode='lines', name='Train'))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Close'], mode='lines', name='Val'))
                fig.add_trace(go.Scatter(x=valid.index, y=valid['Predictions'], mode='lines', name='Predictions'))
                fig.add_trace(go.Scatter(x=[future_date], y=[future_prediction[0,0]], mode='markers', name='Future Prediction', marker=dict(color='LightSkyBlue', size=10)))
                final_pred_price = f"Predicted closing price for {company} with {select_model} on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0, 0]:.2f} with {r2*100:.2f}% accuracy"

                fig.update_layout(
                    title=final_pred_price,
                    xaxis_title='Date',
                    yaxis_title='Close Price INR (₹)',
                    legend=dict(x=0, y=1, traceorder='normal'),
                    template='plotly_dark'
                )
                # print(f"Predicted closing price for on {future_date.strftime('%Y-%m-%d')} is: ₹{future_prediction[0,0]:.2f}")

                return fig, mape, r2, final_pred_price


        def create_mock_data(ticker, start_date, end_date):
            """Create mock stock data when yfinance fails"""
            print(f"Creating mock data for {ticker}")
            # Create date range
            start_dt = pd.to_datetime(start_date)
            end_dt = pd.to_datetime(end_date)
            dates = pd.date_range(start=start_dt, end=end_dt, freq='D')
            
            # Create mock stock data with some trend and noise
            np.random.seed(42)  # For reproducible results
            base_price = 150
            trend = np.linspace(0, 50, len(dates))  # Upward trend
            noise = np.random.normal(0, 5, len(dates))  # Random noise
            close_prices = base_price + trend + noise
            
            # Create OHLC data
            data = []
            for i, (date, close) in enumerate(zip(dates, close_prices)):
                # Generate realistic OHLC from close price
                high = close + abs(np.random.normal(0, 2))
                low = close - abs(np.random.normal(0, 2))
                open_price = close + np.random.normal(0, 1)
                volume = np.random.randint(1000000, 10000000)
                
                data.append({
                    'Date': date,
                    'Open': open_price,
                    'High': high,
                    'Low': low,
                    'Close': close,
                    'Volume': volume
                })
            
            df = pd.DataFrame(data)
            df.set_index('Date', inplace=True)
            return df

        def main(ticker, start_date, end_date, future_date, select_model):
            try:
                data = yf.download(ticker, start=start_date, end=end_date)
                
                # Check if data is empty
                if data.empty:
                    print(f"Warning: No data downloaded for {ticker}, using mock data")
                    data = create_mock_data(ticker, start_date, end_date)
                
                # Flatten multi-level columns if present
                if isinstance(data.columns, pd.MultiIndex):
                    data.columns = data.columns.get_level_values(0)
                
                # Check if Close column exists
                if 'Close' not in data.columns:
                    print(f"Warning: Close column not found in data. Available columns: {data.columns.tolist()}, using mock data")
                    data = create_mock_data(ticker, start_date, end_date)
                
                # Linearregression(data,future_date)
                fig , mape, r2, final_pred_price = model_selection(select_model, data, future_date)
                return fig, mape, r2, "No prediction available"
            except Exception as e:
                print(f"Error in main function: {str(e)}, using mock data")
                # Use mock data as fallback
                data = create_mock_data(ticker, start_date, end_date)
                fig , mape, r2, final_pred_price = model_selection(select_model, data, future_date)
                return fig, mape, r2, "No prediction available"

        
        def main2(ticker, start_date, end_date, period='1y'):
            try:
                # Download stock data
                new_data = yf.download(ticker, start=start_date, end=end_date, auto_adjust=True)
                print(f"Debug main2: Downloaded data shape: {new_data.shape}")
                print(f"Debug main2: Data columns: {new_data.columns.tolist()}")

                # Check if data is empty
                if new_data.empty:
                    print(f"Warning main2: No data downloaded for {ticker}, using mock data")
                    new_data = create_mock_data(ticker, start_date, end_date)

                # Flatten multi-level columns if present
                if isinstance(new_data.columns, pd.MultiIndex):
                    new_data.columns = new_data.columns.get_level_values(0)

                # Candlestick figure
                fig = go.Figure([go.Candlestick(
                    x=new_data.index,
                    open=new_data['Open'],
                    high=new_data['High'],
                    low=new_data['Low'],
                    close=new_data['Close']
                )])
                fig.update_layout(
                    title='Stock Price Candle Stick Chart',
                    xaxis_title='Date',
                    yaxis_title='Close Price INR (₹)',
                    template='plotly_dark'
                )

                # Dash table with formatted columns
                columns = []
                for i in new_data.columns:
                    if i in ['Open', 'High', 'Low', 'Close']:
                        columns.append({
                            "name": i, 
                            "id": i,
                            "type": "numeric",
                            "format": {"specifier": ".2f"}
                        })
                    else:
                        columns.append({"name": i, "id": i})
                
                my_table = dash_table.DataTable(
                    columns=columns,
                    data=new_data.to_dict('records'),
                    style_table={
                        'height': '400px',
                        'overflowY': 'scroll',
                        'overflowX': 'scroll',
                        'color': 'black'
                    },
                    style_header={'backgroundColor': 'rgb(30, 30, 30)', 'color': 'white'},
                    style_data={'backgroundColor': 'rgb(50, 50, 50)', 'color': 'white'},
                    style_cell={'textAlign': 'center', 'fontSize': 12}
                )

                # Use the same data for metrics
                stock_data = new_data
                closing_prices = stock_data['Close']

                # Compute statistics
                mean_price = float(closing_prices.mean())
                median_price = float(closing_prices.median())
                std_dev_price = float(closing_prices.std())
                min_price = float(closing_prices.min())
                max_price = float(closing_prices.max())
                summary_stats = closing_prices.describe().to_dict()

                # Candlestick with min/max markers
                metric_fig = go.Figure(data=[go.Candlestick(
                    x=stock_data.index,
                    open=stock_data['Open'],
                    high=stock_data['High'],
                    low=stock_data['Low'],
                    close=stock_data['Close']
                )])
                metric_fig.add_trace(go.Scatter(
                    x=[closing_prices.idxmin()], y=[min_price],
                    mode='markers+text', name='Min Close',
                    text=f'Min: {min_price:.2f}', textposition='bottom right',
                    marker=dict(color='blue', size=10)
                ))
                metric_fig.add_trace(go.Scatter(
                    x=[closing_prices.idxmax()], y=[max_price],
                    mode='markers+text', name='Max Close',
                    text=f'Max: {max_price:.2f}', textposition='top left',
                    marker=dict(color='red', size=10)
                ))
                metric_fig.update_layout(
                    template="plotly_dark",
                    title=f'{ticker} Closing Prices',
                    xaxis_title='Date',
                    yaxis_title='Price (INR)',
                    xaxis_rangeslider_visible=False
                )

                # Return all components
                return fig, my_table, mean_price, median_price, std_dev_price, min_price, max_price, summary_stats, metric_fig
            except Exception as e:
                print(f"Error in main2 function: {str(e)}, using mock data")
                # Use mock data as fallback
                new_data = create_mock_data(ticker, start_date, end_date)
            
                # Flatten multi-level columns if present
                if isinstance(new_data.columns, pd.MultiIndex):
                    new_data.columns = new_data.columns.get_level_values(0)

                # Candlestick figure
                fig = go.Figure([go.Candlestick(
                    x=new_data.index,
                    open=new_data['Open'],
                    high=new_data['High'],
                    low=new_data['Low'],
                    close=new_data['Close']
                )])
                fig.update_layout(
                    title='Stock Price Candle Stick Chart (Mock Data)',
                    xaxis_title='Date',
                    yaxis_title='Close Price INR (₹)',
                    template='plotly_dark'
                )

                # Dash table with formatted columns
                columns = []
                for i in new_data.columns:
                    if i in ['Open', 'High', 'Low', 'Close']:
                        columns.append({
                            "name": i, 
                            "id": i,
                            "type": "numeric",
                            "format": {"specifier": ".2f"}
                        })
                    else:
                        columns.append({"name": i, "id": i})
                
                my_table = dash_table.DataTable(
                    columns=columns,
                    data=new_data.to_dict('records'),
                    style_table={
                        'height': '400px',
                        'overflowY': 'scroll',
                        'overflowX': 'scroll',
                        'color': 'black'
                    },
                    style_header={'backgroundColor': 'rgb(30, 30, 30)', 'color': 'white'},
                    style_data={'backgroundColor': 'rgb(50, 50, 50)', 'color': 'white'},
                    style_cell={'textAlign': 'center', 'fontSize': 12}
                )

                # Use the same data for metrics
                stock_data = new_data
                closing_prices = stock_data['Close']

                # Compute statistics
                mean_price = float(closing_prices.mean())
                median_price = float(closing_prices.median())
                std_dev_price = float(closing_prices.std())
                min_price = float(closing_prices.min())
                max_price = float(closing_prices.max())
                summary_stats = closing_prices.describe().to_dict()

                # Candlestick with min/max markers
                metric_fig = go.Figure(data=[go.Candlestick(
                    x=stock_data.index,
                    open=stock_data['Open'],
                    high=stock_data['High'],
                    low=stock_data['Low'],
                    close=stock_data['Close']
                )])
                metric_fig.add_trace(go.Scatter(
                    x=[closing_prices.idxmin()], y=[min_price],
                    mode='markers+text', name='Min Close',
                    text=f'Min: {min_price:.2f}', textposition='bottom right',
                    marker=dict(color='blue', size=10)
                ))
                metric_fig.add_trace(go.Scatter(
                    x=[closing_prices.idxmax()], y=[max_price],
                    mode='markers+text', name='Max Close',
                    text=f'Max: {max_price:.2f}', textposition='top left',
                    marker=dict(color='red', size=10)
                ))
                metric_fig.update_layout(
                    template="plotly_dark",
                    title=f'{ticker} Closing Prices (Mock Data)',
                    xaxis_title='Date',
                    yaxis_title='Price (INR)',
                    xaxis_rangeslider_visible=False
                )

                return fig, my_table, mean_price, median_price, std_dev_price, min_price, max_price, summary_stats, metric_fig
        
        # Calculate date range based on period selection
        end_date = pd.Timestamp.now()
        if period == '3mo':
            start_date = end_date - pd.Timedelta(days=90)
        elif period == '6mo':
            start_date = end_date - pd.Timedelta(days=180)
        elif period == '1y':
            start_date = end_date - pd.Timedelta(days=365)
        elif period == '2y':
            start_date = end_date - pd.Timedelta(days=730)
        elif period == '5y':
            start_date = end_date - pd.Timedelta(days=1825)
        elif period == '10y':
            start_date = end_date - pd.Timedelta(days=3650)
        elif period == 'ytd':
            # Year to date - from January 1st of current year
            start_date = pd.Timestamp.now().replace(month=1, day=1)
        elif period == 'max':
            # Maximum available data - use 10 years as a reasonable maximum
            start_date = end_date - pd.Timedelta(days=3650)
        else:
            # Default to 1 year if period is not recognized
            start_date = end_date - pd.Timedelta(days=365)
        
        start_date_str = start_date.strftime('%Y-%m-%d')
        end_date_str = end_date.strftime('%Y-%m-%d')
        
        fig, mape, r2, final_pred_price = main(company, start_date_str, end_date_str, end_date, select_model)
        fig2, my_table, mean_price, median_price, std_dev_price, min_price, max_price, summary_stats, metric_fig = main2(company, start_date_str, end_date_str)
        # ctx = callback_context.triggered[0]
        # route_variable = ctx['props']['href'].split('/')[-1]
        return fig, fig2, html.Div([
            html.H1('Hi, {}'.format(session['username']), style={'color': 'turquoise'}),
            html.H2('{}'.format(session['email'])),

            # html.P('Mean Absolute Percentage Error (MAPE): {:.2f}'.format(mape)),
            # html.P('R -squared (R2) Score: {:.2f}'.format(r2)),
            
            ]) , my_table, html.Div([
                html.H3("Statistics for the period: {}".format(period)),
                html.P("Mean closing price: {:.2f}".format(mean_price)),
                html.P("Median closing price: {:.2f}".format(median_price)),
                html.P("Standard deviation of closing price: {:.2f}".format(std_dev_price)),
                html.P("Minimum closing price: {:.2f}".format(min_price)),
                html.P("Maximum closing price: {:.2f}".format(max_price)),
                
                
            ]), metric_fig

    return app