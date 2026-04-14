# openapi_client.PANApi

All URIs are relative to *http://localhost:5000*

Method | HTTP request | Description
------------- | ------------- | -------------
[**extract_pan**](PANApi.md#extract_pan) | **POST** /panextract | Extract PAN data


# **extract_pan**
> PANResponse extract_pan(image_request)

Extract PAN data

Extract data from a PAN card

### Example


```python
import openapi_client
from openapi_client.models.image_request import ImageRequest
from openapi_client.models.pan_response import PANResponse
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
    api_instance = openapi_client.PANApi(api_client)
    image_request = openapi_client.ImageRequest() # ImageRequest | 

    try:
        # Extract PAN data
        api_response = api_instance.extract_pan(image_request)
        print("The response of PANApi->extract_pan:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling PANApi->extract_pan: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **image_request** | [**ImageRequest**](ImageRequest.md)|  | 

### Return type

[**PANResponse**](PANResponse.md)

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

