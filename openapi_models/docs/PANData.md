# PANData


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**pan_number** | **str** |  | [optional] 
**name** | **str** |  | [optional] 
**father_name** | **str** |  | [optional] 
**date_of_birth** | **str** |  | [optional] 
**confidence** | **float** |  | [optional] 

## Example

```python
from openapi_models.models.pan_data import PANData

# TODO update the JSON string below
json = "{}"
# create an instance of PANData from a JSON string
pan_data_instance = PANData.from_json(json)
# print the JSON string representation of the object
print(PANData.to_json())

# convert the object into a dict
pan_data_dict = pan_data_instance.to_dict()
# create an instance of PANData from a dict
pan_data_from_dict = PANData.from_dict(pan_data_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


