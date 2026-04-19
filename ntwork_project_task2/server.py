from socket import *
import os


# Helper function to handle HTTP responses
def handleResponse(connectionSocket, response, content_type):
    if (int(response) == 200):
        connectionSocket.send("HTTP/1.1 200 ok \r\n".encode())
    elif (int(response) == 404):
        connectionSocket.send("HTTP/1.1 404 not found \r\n".encode())
    elif(int(response) == 307):
        connectionSocket.send("HTTP/1.1 307 temporary redirect \r\n".encode())
        str = "Content-Type: " + content_type + "; charset=utf-8\r\n"
        connectionSocket.send(str.encode())
        connectionSocket.send("\r\n".encode())
   

def http_response(file_path, IP, PORT):
    """
    Generate an HTTP response for a file.
    """
    print(f"Generating HTTP response for file: {file_path}")

    # Determine content type based on file extension
    if file_path.endswith('.html'):
        content_type = 'text/html'

    elif file_path.endswith('.css'):
        content_type = 'text/css'

    elif file_path.endswith('.png'):
        content_type = 'image/png'

    elif file_path.endswith(('.jpg', '.jpeg')):
        content_type = 'image/jpeg'

    elif file_path.endswith('.mp4'):
        content_type = 'video/mp4'
    else:
        # If file extension is unknown, return a 404 error
        print(f"Unknown file type for: {file_path}")
        return request_error404(IP, PORT)
    
    try:
        with open(file_path, "rb") as file:
            body_msg = file.read()

        header_msg = (
            "HTTP/1.1 200 OK\r\n"
            f"Content-Type: {content_type}\r\n"
            f"Content-Length: {len(body_msg)}\r\n\r\n"
        )
        print(f"Successfully serving file: {file_path} with content type: {content_type}")
        return header_msg.encode() + body_msg
    except FileNotFoundError:
        print(f"File not found: {file_path}")
        return request_error404(IP, PORT)
    except Exception as e:
        print(f"Error serving file {file_path}: {str(e)}")
        return request_error404(IP, PORT)


def request_error404(ip, port):
    """
    Generate a 404 error HTTP response.
    """
    # Remove the handleResponse call as it's used incorrectly here
    error_msg = (
        "<html><body>"
        "<h1>Error 404</h1>"
        "<p style='color: red;'>The file is not found</p>"
        f"<p>ip_address: {ip}</p>"
        f"<p>port_number: {port}</p>"
        "</body></html>"
    )

    header_msg = (
        "HTTP/1.1 404 Not Found\r\n"
        "Content-Type: text/html\r\n\r\n"
    )
    print(header_msg)
    return (header_msg + error_msg).encode()


def support_material_request(target_request, client_IP, client_PORT, request_type="image"):
    """
    Handle requests for supporting materials.
    Redirect to external sources if file not found locally.
    
    Parameters:
    - target_request: The base name of the requested material
    - client_IP: Client's IP address for error responses
    - client_PORT: Client's port for error responses
    - request_type: Type of material requested ("image" or "video")
    """
    # Print for debugging
    print(f"Looking for {request_type}: {target_request}")
    
    # Handle case where target_request already has an extension
    if "." in target_request:
        base_name = target_request.split(".")[0]
        ext = target_request.split(".")[1].lower()
    else:
        base_name = target_request
        ext = ""
    
    # Define possible files to look for based on the request type
    possible_files = []
    
    if request_type.lower() == "image" or (ext in ["jpg","png"]):
        # Try all common image extensions
        possible_files = [
            f"{base_name}.jpg",
            f"{base_name}.png",
            target_request  # Original file name as fallback
        ]
        search_type = "image"
        search_url = f"https://www.google.com/search?q={base_name.replace(' ', '+')}&tbm=isch"
        
    elif request_type.lower() == "video" or (ext in ["mp4"]):
        # Try all common video extensions
        possible_files = [
            f"{base_name}.mp4",
            target_request  # Original file name as fallback
        ]
        search_type = "video"
        search_url = f"https://www.youtube.com/results?search_query={base_name.replace(' ', '+')}"
    
    # Try to find any of the possible files
    for file_to_try in possible_files:
        print(f"Trying file: {file_to_try}")
        if os.path.exists(file_to_try):
            print(f"Found {search_type} file: {file_to_try}")
            return http_response(file_to_try, client_IP, client_PORT)
    
    # If we get here, we didn't find any matching file - redirect to search
    print(f"No matching {search_type} file found locally. Redirecting to search: {search_url}")
    
    response = (
        "HTTP/1.1 307 Temporary Redirect\r\n"
        f"Location: {search_url}\r\n\r\n"
    )
    print(f"Sending redirect response: {response}")
    return response.encode()

#__________________________________________________________________________________________________________________________________#
# Server setup
'''
Creates a TCP socket, binds it to port 8080, starts listening for connections.
AF_INET = IPv4, SOCK_STREAM = TCP.
'''
serverPort = 9966
serverSocket = socket(AF_INET, SOCK_STREAM)
serverSocket.bind(('', serverPort))
serverSocket.listen(5)
print(f"The server is ready to listen for requests on port {serverPort}!")

while True:
    connection_Socket, client_Address = serverSocket.accept()  #accept the connection   
    client_IP = client_Address[0]
    client_Port = client_Address[1]
    HTTPRequest = connection_Socket.recv(2048).decode() #messege contain the request details  
    if not HTTPRequest:
        connection_Socket.close()
        continue
    print("Received HTTP Request:")
    print(HTTPRequest)
    print("------------------------")
    #split the request to get the request line from user input

    response = b""  # Initialize response as bytes
    header = HTTPRequest.split("\r\n")
    if len(header) < 1:
        response = request_error404(client_IP, client_Port)
        connection_Socket.sendall(response)
        connection_Socket.close()
        continue

    request_targ = header[0].split()[1].lstrip("/").lower()
    en_list = ["", "en", "index.html", "main_en.html"]
    ar_list = ["ar", "main_ar.html"]

    if request_targ == "":
        response = http_response("main_en.html", client_IP, client_Port)

    elif request_targ in en_list:
        response = http_response("main_en.html", client_IP, client_Port)

    elif request_targ in ar_list:
        response = http_response("main_ar.html", client_IP, client_Port)

    elif request_targ.startswith("supporting_material_en.html"):
        response = http_response(request_targ, client_IP, client_Port)

    elif request_targ.startswith("supporting_material_ar.html"):
        response = http_response(request_targ, client_IP, client_Port)
    
    elif request_targ.endswith("css"):
        response = http_response(request_targ, client_IP, client_Port)

    elif "submit_request" in request_targ or "request_handler" in request_targ:
        # Extract parameters correctly depending on the URL format
        if "=" in request_targ:
            if "submit_request" in request_targ:
                material = request_targ.split("=")[1]
                material_type = "image"  # Default type
            else:
                # Parse query parameters like material=X&type=Y
                query_part = request_targ.split("?")[1] if "?" in request_targ else ""
                params = {}
                for param in query_part.split("&"):
                    if "=" in param:
                        key, value = param.split("=", 1)
                        params[key] = value.replace("+", " ")
                
                material = params.get("material", "")
                material_type = params.get("type", "image")
                
            print(f"Request for material: '{material}', type: '{material_type}'")
            
            # Now handle the material request based on type
            if material_type.lower() == "video":
                print("Processing as video request")
                # For videos, we'll look for common video extensions
                response = support_material_request(material, client_IP, client_Port, request_type="video")
            else:  
                print("Processing as image request (default)")
                response = support_material_request(material, client_IP, client_Port, request_type="image")
        else:
            response = request_error404(client_IP, client_Port)
            handleResponse(connection_Socket,404,"/html")
    else:
        # Attempt to serve the requested file (e.g., styles.css)
        response = http_response(request_targ, client_IP, client_Port)

    connection_Socket.sendall(response)
    connection_Socket.close()