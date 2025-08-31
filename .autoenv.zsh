# Autoenv menu when cd into ~/syntar

echo "🌀 Welcome to Syntar Control Hub"
echo "Choose an option:"
echo "1) Activate venv"
echo "2) Start backend"
echo "3) Stop backend"
echo "4) Start frontend"
echo "5) Stop frontend"
echo "6) Restart backend"
echo "7) Restart frontend"
echo "8) Run health check (CLI)"
echo "q) Quit menu"

read -k option
echo

case $option in
  1) source my-build_extracted/.venv/bin/activate ;;
  2) make -C ~/syntar run-backend ;;
  3) make -C ~/syntar stop-backend ;;
  4) make -C ~/syntar run-frontend ;;
  5) make -C ~/syntar stop-frontend ;;
  6) make -C ~/syntar restart-backend ;;
  7) make -C ~/syntar restart-frontend ;;
  8) make -C ~/syntar check ;;
  q) echo "Exiting menu..." ;;
  *) echo "Invalid option" ;;
esac
