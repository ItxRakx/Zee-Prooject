mkdir -p ~/.streamlit/

echo "\
[theme]\n\
primaryColor='#4f46e5'\n\
backgroundColor='#ffffff'\n\
secondaryBackgroundColor='#f8fafc'\n\
textColor='#1e293b'\n\
font='sans serif'\n\
\n\
[server]\n\
headless = true\n\
enableCORS=false\n\
port = $PORT\n\
" > ~/.streamlit/config.toml
