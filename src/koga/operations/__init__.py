"""Operation layer: one public function per catalog command.

Every command of the catalog (:data:`koga.tool.TOOL`) calls exactly one function of
this package: ``Command.function`` is ``"koga.operations.<group>.<group>_<verb>"``
(``koga.operations.fields.fields_download`` for ``fields download``). Each function
is public and documented, keyword-only with the names of the catalog's options, takes
JSON-friendly inputs (paths as ``str``) and returns a document or a
:class:`~szkarpawa.OperationOutput` with its notices. The work is done by the
modules :mod:`koga.domain`, :mod:`koga.store` and :mod:`koga.fields`; shared helpers
are in :mod:`koga.operations._common`.
"""
