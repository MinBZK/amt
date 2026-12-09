from amt.api.deps import templates
from amt.schema.webform import WebFormField, WebFormFieldType, WebFormOption


def test_form_field_select_escapes_option_labels():
    # given
    field = WebFormField(
        type=WebFormFieldType.SELECT,
        name="organization_id",
        label="Organization",
        options=[WebFormOption(value="1", display_value="</select><img src=x onerror=alert(1)>")],
    )
    template = templates.env.from_string(
        '{% import "macros/form_macros.html.j2" as form_macros %}{{ form_macros.form_field_select("", field) }}'
    )

    # when
    html = template.render(field=field)

    # then
    assert "<img src=x onerror=alert(1)>" not in html
    assert "&lt;/select&gt;&lt;img src=x onerror=alert(1)&gt;" in html
