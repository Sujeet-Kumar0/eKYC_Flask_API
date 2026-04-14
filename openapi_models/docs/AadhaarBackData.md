# AadhaarBackData


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**address** | [**Address**](Address.md) |  | [optional] 
**confidence** | **float** |  | [optional] 

## Example

```python
from openapi_models.models.aadhaar_back_data import AadhaarBackData

# TODO update the JSON string below
json = "{}"
# create an instance of AadhaarBackData from a JSON string
aadhaar_back_data_instance = AadhaarBackData.from_json(json)
# print the JSON string representation of the object
print(AadhaarBackData.to_json())

# convert the object into a dict
aadhaar_back_data_dict = aadhaar_back_data_instance.to_dict()
# create an instance of AadhaarBackData from a dict
aadhaar_back_data_from_dict = AadhaarBackData.from_dict(aadhaar_back_data_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


