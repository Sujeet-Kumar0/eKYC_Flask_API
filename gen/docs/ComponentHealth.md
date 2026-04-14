# ComponentHealth


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**name** | **str** |  | [optional] 
**status** | **str** |  | [optional] 
**message** | **str** |  | [optional] 
**latency_ms** | **float** |  | [optional] 

## Example

```python
from openapi_client.models.component_health import ComponentHealth

# TODO update the JSON string below
json = "{}"
# create an instance of ComponentHealth from a JSON string
component_health_instance = ComponentHealth.from_json(json)
# print the JSON string representation of the object
print(ComponentHealth.to_json())

# convert the object into a dict
component_health_dict = component_health_instance.to_dict()
# create an instance of ComponentHealth from a dict
component_health_from_dict = ComponentHealth.from_dict(component_health_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


