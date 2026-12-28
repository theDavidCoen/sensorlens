# Espresso pulls error_prone_annotations, which references
# javax.lang.model.element.Modifier. That class is absent from android.jar.
-dontwarn javax.lang.model.element.Modifier
