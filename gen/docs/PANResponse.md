# PANResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **int** |  | [optional] 
**message** | **str** |  | [optional] 
**data** | [**PANData**](PANData.md) |  | [optional] 

## Example

```python
from openapi_client.models.pan_response import PANResponse

# TODO update the JSON string below
json = "{}"
# create an instance of PANResponse from a JSON string
pan_response_instance = PANResponse.from_json(json)
# print the JSON string representation of the object
print(PANResponse.to_json())

# convert the object into a dict
pan_response_dict = pan_response_instance.to_dict()
# create an instance of PANResponse from a dict
pan_response_from_dict = PANResponse.from_dict(pan_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


