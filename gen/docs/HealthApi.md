# openapi_client.HealthApi

All URIs are relative to *http://localhost:5000*

Method | HTTP request | Description
------------- | ------------- | -------------
[**check_liveness**](HealthApi.md#check_liveness) | **GET** /health | Liveness check
[**check_readiness**](HealthApi.md#check_readiness) | **GET** /ready | Readiness check
[**download_logs**](HealthApi.md#download_logs) | **GET** /getLogs | Download logs


# **check_liveness**
> LivenessResponse check_liveness()

Liveness check

Simple check that the service is running

### Example


```python
import openapi_client
from openapi_client.models.liveness_response import LivenessResponse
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
    api_instance = openapi_client.HealthApi(api_client)

    try:
        # Liveness check
        api_response = api_instance.check_liveness()
        print("The response of HealthApi->check_liveness:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling HealthApi->check_liveness: %s\n" % e)
```



### Parameters

This endpoint does not need any parameter.

### Return type

[**LivenessResponse**](LivenessResponse.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Service is alive |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **check_readiness**
> ReadinessResponse check_readiness()

Readiness check

Full check of all service components

### Example


```python
import openapi_client
from openapi_client.models.readiness_response import ReadinessResponse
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
    api_instance = openapi_client.HealthApi(api_client)

    try:
        # Readiness check
        api_response = api_instance.check_readiness()
        print("The response of HealthApi->check_readiness:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling HealthApi->check_readiness: %s\n" % e)
```



### Parameters

This endpoint does not need any parameter.

### Return type

[**ReadinessResponse**](ReadinessResponse.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Service is ready |  -  |
**503** | Service is not ready |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **download_logs**
> bytearray download_logs()

Download logs

Download application logs as ZIP archive

### Example


```python
import openapi_client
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
    api_instance = openapi_client.HealthApi(api_client)

    try:
        # Download logs
        api_response = api_instance.download_logs()
        print("The response of HealthApi->download_logs:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling HealthApi->download_logs: %s\n" % e)
```



### Parameters

This endpoint does not need any parameter.

### Return type

**bytearray**

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/zip, application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Log archive |  -  |
**503** | Log download not available |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

