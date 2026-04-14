# openapi_client.AadhaarApi

All URIs are relative to *http://localhost:5000*

Method | HTTP request | Description
------------- | ------------- | -------------
[**extract_aadhaar_back**](AadhaarApi.md#extract_aadhaar_back) | **POST** /aadhaarbackextract | Extract Aadhaar back data
[**extract_aadhaar_front**](AadhaarApi.md#extract_aadhaar_front) | **POST** /aadhaarfrontextract | Extract Aadhaar front data
[**mask_aadhaar**](AadhaarApi.md#mask_aadhaar) | **POST** /aadhaarmasking | Mask Aadhaar number


# **extract_aadhaar_back**
> AadhaarBackResponse extract_aadhaar_back(image_request)

Extract Aadhaar back data

Extract data from the back side of an Aadhaar card (address)

### Example


```python
import openapi_client
from openapi_client.models.aadhaar_back_response import AadhaarBackResponse
from openapi_client.models.image_request import ImageRequest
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
    api_instance = openapi_client.AadhaarApi(api_client)
    image_request = openapi_client.ImageRequest() # ImageRequest | 

    try:
        # Extract Aadhaar back data
        api_response = api_instance.extract_aadhaar_back(image_request)
        print("The response of AadhaarApi->extract_aadhaar_back:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling AadhaarApi->extract_aadhaar_back: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **image_request** | [**ImageRequest**](ImageRequest.md)|  | 

### Return type

[**AadhaarBackResponse**](AadhaarBackResponse.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Successful extraction |  -  |
**400** | Invalid request |  -  |
**503** | Service unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **extract_aadhaar_front**
> AadhaarFrontResponse extract_aadhaar_front(image_request)

Extract Aadhaar front data

Extract data from the front side of an Aadhaar card

### Example


```python
import openapi_client
from openapi_client.models.aadhaar_front_response import AadhaarFrontResponse
from openapi_client.models.image_request import ImageRequest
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
    api_instance = openapi_client.AadhaarApi(api_client)
    image_request = openapi_client.ImageRequest() # ImageRequest | 

    try:
        # Extract Aadhaar front data
        api_response = api_instance.extract_aadhaar_front(image_request)
        print("The response of AadhaarApi->extract_aadhaar_front:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling AadhaarApi->extract_aadhaar_front: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **image_request** | [**ImageRequest**](ImageRequest.md)|  | 

### Return type

[**AadhaarFrontResponse**](AadhaarFrontResponse.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Successful extraction |  -  |
**400** | Invalid request |  -  |
**503** | Service unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **mask_aadhaar**
> AadhaarMaskingResponse mask_aadhaar(image_request)

Mask Aadhaar number

Mask the Aadhaar number in an image

### Example


```python
import openapi_client
from openapi_client.models.aadhaar_masking_response import AadhaarMaskingResponse
from openapi_client.models.image_request import ImageRequest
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
    api_instance = openapi_client.AadhaarApi(api_client)
    image_request = openapi_client.ImageRequest() # ImageRequest | 

    try:
        # Mask Aadhaar number
        api_response = api_instance.mask_aadhaar(image_request)
        print("The response of AadhaarApi->mask_aadhaar:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling AadhaarApi->mask_aadhaar: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **image_request** | [**ImageRequest**](ImageRequest.md)|  | 

### Return type

[**AadhaarMaskingResponse**](AadhaarMaskingResponse.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Successful masking |  -  |
**400** | Invalid request |  -  |
**503** | Service unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

