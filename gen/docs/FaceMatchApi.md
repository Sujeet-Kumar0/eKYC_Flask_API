# openapi_client.FaceMatchApi

All URIs are relative to *http://localhost:5000*

Method | HTTP request | Description
------------- | ------------- | -------------
[**manual_face_match**](FaceMatchApi.md#manual_face_match) | **POST** /manual/aadhaarFaceMatch | Manual face match with threshold
[**match_faces**](FaceMatchApi.md#match_faces) | **POST** /aadhaarfacematch | Match faces


# **manual_face_match**
> FaceMatchResponse manual_face_match(manual_face_match_request)

Manual face match with threshold

Compare faces with custom threshold setting

### Example


```python
import openapi_client
from openapi_client.models.face_match_response import FaceMatchResponse
from openapi_client.models.manual_face_match_request import ManualFaceMatchRequest
from openapi_client.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to http://localhost:5000
# See configuration.py for a list of all supported configuration parameters.
configuration = openapi_client.Configuration(
    host = "http://localhost:5000"
)


# Enter a context with an instance of the API client
with openapi_client.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = openapi_client.FaceMatchApi(api_client)
    manual_face_match_request = openapi_client.ManualFaceMatchRequest() # ManualFaceMatchRequest | 

    try:
        # Manual face match with threshold
        api_response = api_instance.manual_face_match(manual_face_match_request)
        print("The response of FaceMatchApi->manual_face_match:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling FaceMatchApi->manual_face_match: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **manual_face_match_request** | [**ManualFaceMatchRequest**](ManualFaceMatchRequest.md)|  | 

### Return type

[**FaceMatchResponse**](FaceMatchResponse.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Successful comparison |  -  |
**400** | Invalid request |  -  |
**503** | Service unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **match_faces**
> FaceMatchResponse match_faces(face_match_request)

Match faces

Compare faces from two images (typically Aadhaar and selfie)

### Example


```python
import openapi_client
from openapi_client.models.face_match_request import FaceMatchRequest
from openapi_client.models.face_match_response import FaceMatchResponse
from openapi_client.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to http://localhost:5000
# See configuration.py for a list of all supported configuration parameters.
configuration = openapi_client.Configuration(
    host = "http://localhost:5000"
)


# Enter a context with an instance of the API client
with openapi_client.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = openapi_client.FaceMatchApi(api_client)
    face_match_request = openapi_client.FaceMatchRequest() # FaceMatchRequest | 

    try:
        # Match faces
        api_response = api_instance.match_faces(face_match_request)
        print("The response of FaceMatchApi->match_faces:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling FaceMatchApi->match_faces: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **face_match_request** | [**FaceMatchRequest**](FaceMatchRequest.md)|  | 

### Return type

[**FaceMatchResponse**](FaceMatchResponse.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Successful comparison |  -  |
**400** | Invalid request |  -  |
**503** | Service unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

