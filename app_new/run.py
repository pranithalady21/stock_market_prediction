from app import create_app

# Run the app
if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=8050, host='127.0.0.1')