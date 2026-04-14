# LivenessResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **str** |  | [optional] 
**timestamp** | **datetime** |  | [optional] 

## Example

```python
from openapi_client.models.liveness_response import LivenessResponse

# TODO update the JSON string below
json = "{}"
# create an instance of LivenessResponse from a JSON string
liveness_response_instance = LivenessResponse.from_json(json)
# print the JSON string representation of the object
print(LivenessResponse.to_json())

# convert the object into a dict
liveness_response_dict = liveness_response_instance.to_dict()
# create an instance of LivenessResponse from a dict
liveness_response_from_dict = LivenessResponse.from_dict(liveness_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


